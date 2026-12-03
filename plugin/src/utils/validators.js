const isValidEmail = (email) => {
    const emailRegex = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
    return emailRegex.test(email);
}

function isValidUrl(url) {
    const regex = /^(https?:\/\/)?([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}(\/[^\s]*)?$/;
    return regex.test(url);
}

function isValidIp(ip) {
    const regex = /^(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(?:\/(?:[0-9]|[1-2][0-9]|3[0-2]))?$/;
    return regex.test(ip)
}

const formatDateAMPM = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleString("en-GB", {
        day: "2-digit",
        month: "long",
        hour: "2-digit",
        minute: "2-digit",
        hour12: true, // Use 12-hour format
    }).replace(",", " at");
}

function formatElapsedTime(startIso, endIso) {
    const startTime = new Date(startIso);
    const endTime = new Date(endIso);
  
    const diffInSeconds = Math.floor((endTime - startTime) / 1000);
  
    const hours = Math.floor(diffInSeconds / 3600);
    const minutes = Math.floor((diffInSeconds % 3600) / 60);
    const seconds = diffInSeconds % 60;
  
    const parts = [];
    if (hours > 0) parts.push(`${hours} hr`);
    if (minutes > 0) parts.push(`${minutes} min`);
    if (seconds > 0 || parts.length === 0) parts.push(`${seconds} sec`);
  
    return parts.join(' ');
}  

export { isValidEmail, isValidUrl, isValidIp, formatDateAMPM, formatElapsedTime };