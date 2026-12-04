# PentestAI Contact Form — Email Configuration

The Support page Contact form posts to `POST /contact/submit` (also available as `POST /api/contact/submit`). The backend:

1. Validates and sanitizes inputs  
2. Stores the enquiry in `contact_enquiries`  
3. Sends an admin notification to `CONTACT_RECEIVER_EMAIL`  
4. Sends a branded confirmation to the customer  

Emails are **never** sent from the browser.

Brand images (logo + “Smarter Security Starts Here” banner) are embedded as **inline PNG CID attachments** so Gmail/Outlook show them even when `BACKEND_URL` is not publicly reachable. SVG is not used in mail — many clients block it.

## Required environment variables

Set these on the **backend** host (local `.env`, Railway, etc.):

| Variable | Example | Purpose |
|----------|---------|---------|
| `SMTP_HOST` | `smtp.gmail.com` | SMTP server |
| `SMTP_PORT` | `587` | Usually 587 (STARTTLS) or 465 (SSL) |
| `SMTP_ENCRYPTION` | `starttls` | `starttls`, `ssl`, or `none` |
| `SMTP_USER` | your Gmail address | SMTP login |
| `SMTP_PASSWORD` | App Password | **Not** your normal Gmail password |
| `SMTP_FROM_EMAIL` | `vibhudixit88@gmail.com` | From / authorized sender |
| `SMTP_FROM_NAME` | `PentestAI` | Display name |
| `CONTACT_RECEIVER_EMAIL` | `vibhudixit88@gmail.com` | Admin inbox |
| `BACKEND_URL` | `https://your-api.example.com` | Used for logo URL in HTML emails |
| `INTERFACE_URL` | `https://pentest.vibhudixit.in` | Link in customer email |

## Gmail App Password

1. Enable 2-Step Verification on the Google account.  
2. Create an **App password** (Google Account → Security → App passwords).  
3. Put that 16-character value in `SMTP_PASSWORD`.  

## Production notes

- Configure the same SMTP variables in your backend hosting environment.  
- Ensure `BACKEND_URL` is the public API origin so `/static/pentestai-logo.svg` loads in emails.  
- Vercel hosts the frontend only — set `VITE_BACKEND` to the production API URL.  
- Do not commit secrets. Rotate App Passwords if exposed.

## Testing locally

1. Fill SMTP vars in `backend/.env`.  
2. Restart the FastAPI server.  
3. Open Support → Contact, submit a real enquiry.  
4. Confirm admin mail at `CONTACT_RECEIVER_EMAIL` and customer confirmation at the submitted address.  
5. Invalid fields should show validation errors; spam honeypot field must stay empty.
