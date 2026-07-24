# 🎙️ MZT Luxury Infinix Hot 40i Voice Controller (No-Code App)

Welcome! As a professional application builder, I have designed and built a fully automated, hands-free voice control application tailored specifically to your **Infinix Hot 40i** smartphone running Android 13/XOS 13.

The interface is custom-tailored with a premium **MZT brand logo** and a gorgeous **black & gold luxury theme**!

Because you mentioned you **do not know the ABCs of coding and don't want to write a single line of code**, this application comes with **1-click startup double-clickable scripts** (`run.bat` for Windows, `run.sh` for Mac/Linux) which will automatically handle everything (installing packages, configuring venv, and running the app) with a single click.

---

## 🌟 Application Features
- **Hands-Free Wireless Connection**: Connects to your phone over Wi-Fi using Android's native Wireless Debugging (no USB cables needed!).
- **MZT Luxury Brand Integration**: Pre-styled with a customized obsidian-black background, gold highlights, and the brand insignia logo.
- **Dynamic Element Selector**: Dumps the phone screen instantly, identifies layout structures, and lets you speak actions to tap any button or text on the screen (e.g., saying *"click Search"* will automatically find the search bar and press it).
- **Custom Conversational NLP Engine**: Recognizes commands seamlessly, ignoring filler words like *"please"*, *"hey assistant"*, or *"can you"*.
- **Auto-Configurator**: Auto-installs its own python packages, isolated safely in a virtual environment, so nothing conflicts with your PC.

---

## 🛠️ Step 1: Setting up your Infinix Hot 40i (Only do this once!)

On your **Infinix Hot 40i** (Android 13 / XOS 13):

1. **Enable Developer Options**:
   - Go to your phone's **Settings** ⚙️.
   - Tap **My Phone** (or **About Phone**).
   - Scroll down and find **Build Number** and tap it **7 times** quickly.
   - Enter your lock-screen PIN/pattern if requested. You will see a message: *"You are now a developer!"*.
2. **Enable Wireless Debugging**:
   - Go back to the main **Settings** page ⚙️.
   - Scroll down to the bottom and tap **System** ➡️ **Developer options**.
   - Scroll down and toggle **ON** **Wireless Debugging**. (If it asks you to confirm, tap **Allow**).
3. **Get your IP Address and Port**:
   - Tap on the actual text **"Wireless Debugging"** to open its sub-menu.
   - Under **IP address & Port**, you will see numbers like: `192.168.1.5:43211`.
   - The first set of numbers is your **IP Address** (`192.168.1.5`), and the last numbers after the colon (`:`) is your **Port** (`43211`).
   - *Note: Keep your phone connected to the same Wi-Fi network as your computer.*
4. **Android 13 Initial Pairing (First Connection Only)**:
   - In the Wireless Debugging screen, click **Pair device with pairing code**.
   - Note the **Pairing Code** and the **IP Address & Port** shown on this pop-up.
   - On the application connection panel, check "Initial Pairing Setup" to easily authorize and pair your device with your computer permanently before clicking connect.

---

## 📦 Step 2: Ensure ADB is Installed on your PC

To communicate with your phone wirelessly, the app uses a standard tool called **ADB (Android Debug Bridge)**.
- If you don't have ADB installed yet, simply download the lightweight [Android Platform Tools for Windows](https://dl.google.com/android/repository/platform-tools-latest-windows.zip) or [Platform Tools for Mac](https://dl.google.com/android/repository/platform-tools-latest-darwin.zip).
- Extract the downloaded folder on your computer.
- Add the extracted folder path to your system's Environment Variables (PATH), or place the `adb.exe` file inside your voice controller folder, and you are ready!

---

## 🚀 Step 3: How to Run the App (No Coding Needed!)

### On Windows PC:
1. Double-click the file named **`run.bat`**.
2. A console window will pop up and automatically set up the python packages.
3. The beautiful luxury desktop Voice Controller interface will open.

### On Mac / Linux:
1. Open your terminal.
2. Run `chmod +x run.sh` (to give it launch permission).
3. Run `./run.sh` or double-click `run.sh` to start.

---

## 🎮 Step 4: Controlling Your Phone

1. **Connect**:
   - Type your phone's Wireless Debugging **IP Address** and **Port** into the input boxes at the top of the application.
   - Click **Connect Phone**. The status indicator will turn into a green circle: **Status: Connected 🟢**.
2. **Speak**:
   - Click the big **🎤 Start Listening** button. It will turn red indicating it is listening.
   - Speak your command clearly! Here are some fun commands you can try:

### 🗣️ Ultimate Voice Commands Cheatsheet

| Spoken Command | What it Does on your Infinix Phone |
| :--- | :--- |
| **"Open Chrome"** (or YouTube, WhatsApp, Facebook, settings) | Launches the app instantly. |
| **"Click Search"** (or click any text/button on your screen) | Scans the screen and taps that button automatically. |
| **"Type Hello World"** | Types words directly into any text/input box currently active on your phone. |
| **"Scroll Down"** / **"Scroll Up"** | Mimics your finger swiping down/up to read articles or social feeds. |
| **"Scroll Left"** / **"Scroll Right"** | Swipes left/right to browse home screen pages or photo galleries. |
| **"Go Back"** | Simulates pressing the phone's hardware Back button. |
| **"Go Home"** | Minimizes everything and returns you to your main XOS 13 desktop. |
| **"Show Recents"** | Opens your active app list so you can toggle between apps. |
| **"Press Enter"** | Presses the virtual keyboard Enter key (submits forms, searches). |
| **"Volume Up"** / **"Volume Down"** | Controls system volume hands-free. |
| **"Google pizza places"** | Opens a browser and searches for whatever you said. |

---

## 📋 Software Requirements (Installed automatically by `run` script)
If you wish to know what libraries we used to construct this under the hood:
- `speech_recognition` (Speech-to-Text translation engine)
- `PyAudio` (Interface to your PC microphone stream)
- `Pillow` (Renders the luxury brand logo dynamically)
- `Tkinter` (Modern Native Desktop Graphical Interface)
- `ADB (Android Debug Bridge)` (Natively pre-installed or downloaded on PC)
