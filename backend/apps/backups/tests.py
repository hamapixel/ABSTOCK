from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.test import TestCase,Client,override_settings
from django.urls import reverse
from apps.accounts.services import create_account
from apps.accounts.models import SecurityEvent
from .services import BackupError,create,lookup,digest,automatic,restore

class BackupTests(TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.settings=override_settings(BACKUP_DIR=Path(self.tmp.name));self.settings.enable();self.addCleanup(self.settings.disable)
        owner=create_account("admin","G7m!q2Vz")
        self.client.force_login(owner.user)
        s=self.client.session;s["verified_version"]=owner.session_version;s.save()
    def fake_run(self,args,timeout=900):
        if args[0]=="pg_dump": Path(args[args.index("--file")+1]).write_bytes(b"PGDMP-test")
    def post(self,url,data):
        return self.client.post(url,data,content_type="application/json")
    def test_private_and_password(self):
        self.assertEqual(Client().get("/api/v1/backups/").status_code,403)
        self.assertEqual(Client().get("/api/v1/security/audit/").status_code,403)
        self.assertEqual(self.post("/api/v1/backups/",{"password":"wrong"}).status_code,400)
        self.assertFalse(list(Path(self.tmp.name).glob("*.dump")))
    def test_create_download_and_audit(self):
        with patch("apps.backups.services.run",side_effect=self.fake_run):
            r=self.post("/api/v1/backups/",{"password":"G7m!q2Vz"})
        self.assertEqual(r.status_code,201,r.content);name=r.json()["name"]
        path,meta=lookup(name);self.assertEqual(digest(path),meta["sha256"])
        self.assertEqual(self.client.get("/api/v1/backups/").json()["count"],1)
        url="/api/v1/backups/"+name+"/download/"
        self.assertEqual(self.client.get(url).status_code,405)
        self.assertEqual(self.post(url,{"password":"bad"}).status_code,400)
        result=self.post(url,{"password":"G7m!q2Vz"})
        self.assertEqual(result.status_code,200)
        with ZipFile(BytesIO(b"".join(result.streaming_content))) as archive:
            self.assertEqual(archive.read(name),b"PGDMP-test")
            self.assertIn(name.removesuffix(".dump")+".json",archive.namelist())
        # Django's test client closes the streaming response after iteration.
        # Closing again sends request_finished outside the test client's guard.
        self.assertTrue(result.closed)
        self.assertIn("attachment",result["Content-Disposition"])
        self.assertTrue(SecurityEvent.objects.filter(action="backup_download").exists())
        self.assertGreaterEqual(self.client.get("/api/v1/security/audit/").json()["count"],2)
    def test_corruption_and_traversal(self):
        with patch("apps.backups.services.run",side_effect=self.fake_run):
            item=create()
        path,_=lookup(item["name"]);path.write_bytes(b"PGDMP-fake")
        self.assertEqual(self.post("/api/v1/backups/"+item["name"]+"/download/",{"password":"G7m!q2Vz"}).status_code,404)
        with self.assertRaises(BackupError): lookup("../secret.dump")
        with self.assertRaises(BackupError): restore(item["name"])
    def test_failed_backup_not_published(self):
        with patch("apps.backups.services.run",side_effect=BackupError("failed")):
            with self.assertRaises(BackupError): create()
        self.assertFalse(list(Path(self.tmp.name).glob("*.dump")))
        self.assertFalse(list(Path(self.tmp.name).glob("*.part")))
    def test_daily_backup_once_and_manual_kept(self):
        with patch("apps.backups.services.run",side_effect=self.fake_run):
            create();automatic();automatic()
        self.assertEqual(len(list(Path(self.tmp.name).glob("*-auto-*.dump"))),1)
        self.assertEqual(len(list(Path(self.tmp.name).glob("*-manual-*.dump"))),1)
    def test_csrf_required(self):
        c=Client(enforce_csrf_checks=True)
        c.cookies=self.client.cookies
        self.assertEqual(c.post("/api/v1/backups/",{"password":"G7m!q2Vz"},content_type="application/json").status_code,403)
