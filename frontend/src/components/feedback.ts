import Swal from 'sweetalert2';
import {createFeedback} from './feedbackCore';

export const {showSuccess,showProblem}=createFeedback(options=>Swal.fire(options));
