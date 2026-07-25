# 👑 Migi Voice AI — Android Offline Learning Assistant

Welcome to **Migi Voice AI** (com.migi.ai), your premium, royal, hands-free personal helper custom-made for your **Infinix Hot 40i** phone!

This application is built with pure, high-performance **Kotlin** and **Jetpack Compose** using Clean Architecture and SOLID principles. It operates **100% offline**, allowing you to control your phone completely by voice.

We have included a pre-compiled, fully ready-to-install application file directly inside the project root: **`migi_ai_voicecontrol.apk`**! You can download and install it immediately.

---

## 🛠 How to Install Migi AI on Your Infinix Hot 40i

Since you have wireless debugging enabled and same-network Wi-Fi setup, installing Migi is incredibly simple. Follow these steps:

### Step 1: Copy the App to Your Phone
1. Connect your Infinix Hot 40i to your computer via USB (or wireless debugging).
2. Copy the file **`migi_ai_voicecontrol.apk`** from your computer to your phone's internal storage or SD Card.

### Step 2: Install the Application
1. On your Infinix phone, open the **File Manager** (or File Master) app.
2. Navigate to where you copied the file.
3. Tap **`migi_ai_voicecontrol.apk`** and select **Install**.
   - *Note: If XOS warns you about "Unknown Sources", click "Allow" or "Install Anyway". This is standard for apps installed outside the Google Play Store.*

### Step 3: Grant Permissions on Startup
When you launch the **Migi AI** app, you will see a beautiful dark and royal gold setup console. To start using it, tap the gold buttons to enable the three required system settings:
1. **Microphone Access:** Allows Migi to hear when you say "Migi" or tap the bubble.
2. **Accessibility Service:** Tap **Enable**, locate **Migi AI** in the list, and turn it ON. This allows Migi's fingers to programmatically click, type, scroll, and navigate on your behalf.
3. **Floating Overlay (Draw over other apps):** Tap **Allow** and toggle Migi to ON. This enables your beautiful custom crown bubble floating on your screen.

---

## 🧠 How Migi AI Works & How to Use It

Migi operates on a **hybrid trigger model** designed to preserve battery and respect your privacy.

### Method 1: The Wake Word ("MIGI")
1. Simply say **"Migi"** (pronounced like *Mee-Ghee*) out loud, even if your phone's screen is locked or turned off.
2. Your phone will instantly **beep and vibrate**, and a visual indicator will show that Migi is listening.
3. Speak your voice command (e.g., *"open YouTube"* or *"scroll down"*).

### Method 2: The Floating Crown Bubble
1. You will see a beautiful circular floating bubble with your custom **MZT Gold Crown** logo on your screen. You can drag this bubble anywhere.
2. Tap the bubble once.
3. The phone will instantly beep and start listening for your voice command immediately—no need to say "Migi"!

---

## 🏫 How to Use the "Learning Console" (Offline Learning Machine)

One of Migi's most powerful capabilities is its **Offline Learning Mode**. This allows you to teach Migi custom voice commands on the fly without any internet connection!

### Example 1: Teaching Migi to send a message automatically
1. Open the Migi AI app.
2. Scroll to the **Migi AI Learning Console** section.
3. In the text field **"When I say..."**, type: `send my message`
4. Under **"Migi should do this action:"**, select **Click On-Screen Text**.
5. In the parameter field, type the exact text of the button to click: `send`
6. Tap the gold button **"Teach Migi This Action"**.

🎉 **You're Done!** Now, whenever you say *"Migi, send my message"*, Migi will automatically look at your active chat screen, find the "send" button, and click it for you!

### Example 2: Teaching Migi to type a custom greeting
1. In **"When I say..."**, type: `say hello`
2. Select **Type Custom Text**.
3. In the parameter field, type: `Hello, how are you doing today?`
4. Tap **"Teach Migi This Action"**.

Now, whenever you say *"Migi, say hello"*, Migi will find the active text input box on WhatsApp, Messenger, or any app, and type the greeting for you!

### Example 3: Teaching Migi to open your favorite app
1. In **"When I say..."**, type: `go to chat`
2. Select **Launch Installed App**.
3. In the parameter field, type: `whatsapp`
4. Tap **"Teach Migi This Action"**.

Now, saying *"Migi, go to chat"* will instantly launch WhatsApp!

---

## 🌐 Optional Cloud AI Integrations

While Migi works completely offline for phone controls and custom learned macros, you can optionally connect Migi to **Google Gemini** or **DeepSeek** to ask general questions or make searches!

1. Open the Migi AI app settings.
2. Select **Google Gemini** or **DeepSeek** and paste your API key securely.
3. Tap **Save Configurations**.
4. Now, speak any general query that isn't a phone command, such as *"Who made the Taj Mahal?"* or *"What is the recipe for biryani?"*.
5. Migi will automatically consult the AI, and read the answer back to you out loud via Text-To-Speech!
