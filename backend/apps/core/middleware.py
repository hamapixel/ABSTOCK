class PrivateApiMiddleware:
    """Do not let shared proxies or browser caches retain business data."""
    def __init__(self,get_response):
        self.get_response=get_response
    def __call__(self,request):
        response=self.get_response(request)
        if request.path.startswith("/api/"):
            response["Cache-Control"]="private, no-store, max-age=0"
        return response
