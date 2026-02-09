import { initializeApp } from "https://www.gstatic.com/firebasejs/10.7.1/firebase-app.js";
import { getAnalytics } from "https://www.gstatic.com/firebasejs/10.7.1/firebase-analytics.js";
import { getAuth } from "https://www.gstatic.com/firebasejs/10.7.1/firebase-auth.js";

// Your web app's Firebase configuration
const firebaseConfig = {
    apiKey: "AIzaSyBXC5Ad1O8IXCy_BK9QuoYC-OUf2wJUoTw",
    authDomain: "stegvault-4cdcc.firebaseapp.com",
    projectId: "stegvault-4cdcc",
    storageBucket: "stegvault-4cdcc.firebasestorage.app",
    messagingSenderId: "376611717286",
    appId: "1:376611717286:web:fdb155620b9e7b0b45f467",
    measurementId: "G-GXDGQJENKD"
};

// Initialize Firebase
const app = initializeApp(firebaseConfig);
const analytics = getAnalytics(app);
const auth = getAuth(app);

export { app, analytics, auth };
