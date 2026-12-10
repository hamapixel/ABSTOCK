import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import 'sweetalert2/dist/sweetalert2.min.css';
import './styles.css';
import './auth.css';
import './products/products.css';
import './products/dialogs.css';
createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>);
