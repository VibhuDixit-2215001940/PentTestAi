// Load required modules
import { EmailClient } from "@azure/communication-email";

// Get the connection string from environment variables
const connectionString = import.meta.env.VITE_MAIL_CNN_STRING;

// Lazy initialization of client - only create when actually sending email
let client = null;

function getEmailClient() {
  if (!client) {
    if (!connectionString || connectionString === 'placeholder' || !connectionString.includes('endpoint=')) {
      throw new Error('Invalid or missing Azure Communication Services connection string. Please set VITE_MAIL_CNN_STRING in your .env file.');
    }
    client = new EmailClient(connectionString);
  }
  return client;
}

/**
 * Sends an email using Azure Communication Services.
 *
 * @param {string} sender - Sender email address.
 * @param {string | string[]} recievers - Recipient(s) email address(es).
 * @param {string} subject - Email subject.
 * @param {string} plainText - Plain text body.
 * @param {string} html - HTML body.
 * @returns {Promise<any>} Result of the email send operation.
 */
export default async function sendMail(sender, recievers, subject, plainText, html) {
  const senderAddress =
    typeof sender === "string" && sender.trim()
      ? sender.trim()
      : "DoNotReply@onmeridian.com";

  const toRecipients = Array.isArray(recievers)
    ? recievers.map(email => ({ address: email }))
    : [{ address: recievers }];

  const emailMessage = {
    senderAddress,
    content: {
      subject: subject,
      plainText: plainText || "",
      html: html || "",
    },
    recipients: {
      to: toRecipients,
    },
  };

  try {
    const emailClient = getEmailClient();
    const poller = await emailClient.beginSend(emailMessage);
    const result = await poller.pollUntilDone();
    console.log("✅ Email send result:", result);

    if (!result || result.status !== "Succeeded") {
      throw new Error("❌ Email sending failed!");
    }

    return result;
  } catch (error) {
    console.error("❌ Error in sendMail:", error);
    throw error;
  }
}
