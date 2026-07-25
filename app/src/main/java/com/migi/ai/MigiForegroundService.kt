package com.migi.ai

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.SharedPreferences
import android.content.pm.ServiceInfo
import android.hardware.camera2.CameraAccessException
import android.hardware.camera2.CameraManager
import android.media.AudioManager
import android.media.ToneGenerator
import android.net.Uri
import android.os.*
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.text.TextUtils
import android.util.Log
import android.widget.Toast
import androidx.core.app.NotificationCompat
import com.migi.ai.data.repository.LearningRepositoryImpl
import com.migi.ai.domain.model.LearnedCommand
import com.migi.ai.domain.repository.LearningRepository
import okhttp3.*
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import org.json.JSONArray
import org.json.JSONObject
import java.io.BufferedReader
import java.io.IOException
import java.io.InputStreamReader
import java.io.PrintWriter
import java.net.Socket
import java.util.ArrayList
import java.util.Locale

class MigiForegroundService : Service() {

    companion object {
        private const val TAG = "MigiForegroundService"
        private const val CHANNEL_ID = "MigiServiceChannel"
        private var running = false

        fun isRunning(): Boolean = running
    }

    private var speechRecognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null
    private var wakeLock: PowerManager.WakeLock? = null
    private var vibrator: Vibrator? = null
    private var toneGenerator: ToneGenerator? = null

    private var isListeningForWakeWord = true
    private var isDestroyed = false

    private lateinit var httpClient: OkHttpClient
    private lateinit var prefs: SharedPreferences
    private lateinit var learningRepository: LearningRepository

    // TCP socket fields for real-time remote PC link
    private var pcSocket: Socket? = null
    private var socketWriter: PrintWriter? = null
    private var socketReader: BufferedReader? = null
    private val socketHandler = Handler(Looper.getMainLooper())

    private val speechRestartHandler = Handler(Looper.getMainLooper())
    private val speechRestartRunnable = Runnable { startListening() }

    private val bubbleReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            if ("com.migi.ai.START_COMMAND_LISTENING" == intent?.action) {
                triggerWakeConfirmation()
                startListeningForCommand()
            }
        }
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        running = true
        isDestroyed = false

        prefs = getSharedPreferences("migi_prefs", Context.MODE_PRIVATE)
        learningRepository = LearningRepositoryImpl(this)
        httpClient = OkHttpClient()

        vibrator = getSystemService(Context.VIBRATOR_SERVICE) as? Vibrator
        toneGenerator = ToneGenerator(AudioManager.STREAM_NOTIFICATION, 100)

        val pm = getSystemService(Context.POWER_SERVICE) as? PowerManager
        if (pm != null) {
            wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "MigiAI::BackgroundListening")
            wakeLock?.acquire(10 * 60 * 1000L /*10 minutes fallback*/)
        }

        createNotificationChannel()
        val notificationIntent = Intent(this, MainActivity::class.java)
        val pendingIntent = PendingIntent.getActivity(
            this, 0, notificationIntent, PendingIntent.FLAG_IMMUTABLE
        )

        val notification: Notification = NotificationCompat.Builder(this, CHANNEL_ID)
            .setContentTitle("Migi AI is Listening")
            .setContentText("Say 'Migi' or control your linked PC remotely by voice.")
            .setSmallIcon(R.drawable.ic_launcher_foreground)
            .setContentIntent(pendingIntent)
            .setPriority(NotificationCompat.PRIORITY_LOW)
            .build()

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            startForeground(1, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
        } else {
            startForeground(1, notification)
        }

        tts = TextToSpeech(this) { status ->
            if (status == TextToSpeech.SUCCESS) {
                tts?.language = Locale.getDefault()
            }
        }

        initializeSpeechRecognizer()

        // Establish real-time connection to PC link relay server
        connectToPcRelayServer()

        val filter = IntentFilter("com.migi.ai.START_COMMAND_LISTENING")
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            registerReceiver(bubbleReceiver, filter, Context.RECEIVER_NOT_EXPORTED)
        } else {
            registerReceiver(bubbleReceiver, filter)
        }
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        startListening()
        return START_STICKY
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val serviceChannel = NotificationChannel(
                CHANNEL_ID,
                "Migi AI Foreground Service",
                NotificationManager.IMPORTANCE_LOW
            )
            val manager = getSystemService(NotificationManager::class.java)
            manager?.createNotificationChannel(serviceChannel)
        }
    }

    private fun initializeSpeechRecognizer() {
        speechRecognizer?.destroy()
        speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this).apply {
            setRecognitionListener(object : RecognitionListener {
                override fun onReadyForSpeech(params: Bundle?) {
                    Log.d(TAG, "onReadyForSpeech")
                }

                override fun onBeginningOfSpeech() {
                    Log.d(TAG, "onBeginningOfSpeech")
                }

                override fun onRmsChanged(rmsdB: Float) {}
                override fun onBufferReceived(buffer: ByteArray?) {}
                override fun onEndOfSpeech() {
                    Log.d(TAG, "onEndOfSpeech")
                }

                override fun onError(error: Int) {
                    Log.d(TAG, "SpeechRecognizer error: $error")
                    if (!isDestroyed) {
                        speechRestartHandler.removeCallbacks(speechRestartRunnable)
                        speechRestartHandler.postDelayed(speechRestartRunnable, 1000)
                    }
                }

                override fun onResults(results: Bundle?) {
                    val matches = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    if (!matches.isNullOrEmpty()) {
                        handleSpeechResults(matches)
                    } else {
                        restartContinuousListening()
                    }
                }

                override fun onPartialResults(partialResults: Bundle?) {}
                override fun onEvent(eventType: Int, params: Bundle?) {}
            })
        }
    }

    private fun startListening() {
        if (isDestroyed) return

        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, packageName)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, "en-US")
            putExtra(RecognizerIntent.EXTRA_SUPPORTED_LANGUAGES, arrayOf("en-US", "ur-PK", "hi-IN"))
        }

        try {
            speechRecognizer?.startListening(intent)
        } catch (e: Exception) {
            Log.e(TAG, "Error starting SpeechRecognizer: ${e.message}")
            initializeSpeechRecognizer()
            speechRestartHandler.postDelayed(speechRestartRunnable, 1500)
        }
    }

    private fun handleSpeechResults(matches: ArrayList<String>) {
        if (isListeningForWakeWord) {
            var detected = false
            for (match in matches) {
                val clean = match.lowercase()
                if (clean.contains("migi") || clean.contains("mee ghee") || clean.contains("mickey") || clean.contains("megee")) {
                    detected = true
                    break
                }
            }

            if (detected) {
                triggerWakeConfirmation()
                startListeningForCommand()
            } else {
                restartContinuousListening()
            }
        } else {
            val spokenText = matches[0]
            Log.d(TAG, "Spoken Command: $spokenText")
            processSpokenCommand(spokenText)
        }
    }

    private fun triggerWakeConfirmation() {
        vibrator?.vibrate(VibrationEffect.createOneShot(120, VibrationEffect.DEFAULT_AMPLITUDE))
        toneGenerator?.startTone(ToneGenerator.TONE_PROP_BEEP2, 180)
        showToastOnMainThread("Migi listening...")
    }

    private fun startListeningForCommand() {
        isListeningForWakeWord = false
        initializeSpeechRecognizer()
        startListening()

        speechRestartHandler.removeCallbacks(speechRestartRunnable)
        speechRestartHandler.postDelayed({
            if (!isListeningForWakeWord) {
                isListeningForWakeWord = true
                restartContinuousListening()
            }
        }, 6000)
    }

    private fun restartContinuousListening() {
        isListeningForWakeWord = true
        initializeSpeechRecognizer()
        startListening()
    }

    private fun processSpokenCommand(command: String) {
        val query = command.lowercase().trim()

        // --- NEW: REAL-TIME PHONE-TO-PC DUAL VOICE REMOTE LINKS ---
        if (query.startsWith("pc ")) {
            val pcCommand = command.trim()
            sendPayloadToPcRelay(pcCommand)
            restartContinuousListening()
            return
        }

        // 1. OFFLINE SYSTEM NAVIGATION & ACTIONS
        if (query == "go home") {
            executeOnAccessibility { it.triggerHome() }
            restartContinuousListening()
            return
        }
        if (query == "go back") {
            executeOnAccessibility { it.triggerBack() }
            restartContinuousListening()
            return
        }
        if (query == "show recents" || query == "recent apps" || query == "recents") {
            executeOnAccessibility { it.triggerRecents() }
            restartContinuousListening()
            return
        }
        if (query == "open notifications" || query == "show notifications") {
            executeOnAccessibility { it.triggerNotifications() }
            restartContinuousListening()
            return
        }

        // 2. SCROLLING & SWIPING
        if (query == "scroll down") {
            executeOnAccessibility { it.triggerScroll(true) }
            restartContinuousListening()
            return
        }
        if (query == "scroll up") {
            executeOnAccessibility { it.triggerScroll(false) }
            restartContinuousListening()
            return
        }
        if (query == "scroll left") {
            executeOnAccessibility { it.triggerSwipeSide(false) }
            restartContinuousListening()
            return
        }
        if (query == "scroll right") {
            executeOnAccessibility { it.triggerSwipeSide(true) }
            restartContinuousListening()
            return
        }

        // 3. LAUNCH APPS (e.g. "open chrome", "open youtube", "open whatsapp", "open facebook", "open settings")
        if (query.startsWith("open ")) {
            val appName = query.substring(5).trim()
            launchAppByName(appName)
            restartContinuousListening()
            return
        }

        // 4. SCREEN INTERACTION (e.g. "click search", "click chat", "click send", or clicks of any text/button)
        if (query.startsWith("click ")) {
            val clickTarget = query.substring(6).trim()
            executeOnAccessibility { it.triggerClick(clickTarget) }
            restartContinuousListening()
            return
        }

        // 5. INPUTTING TEXT (e.g. "type hello world", "type good morning")
        if (query.startsWith("type ")) {
            val textToType = query.substring(5).trim()
            executeOnAccessibility { it.triggerType(textToType) }
            restartContinuousListening()
            return
        }

        // 6. PRESS ENTER (Keyboard submission)
        if (query == "press enter") {
            executeOnAccessibility { it.triggerType("\n") }
            restartContinuousListening()
            return
        }

        // 7. GOOGLE SEARCH TRIGGER (e.g. "google best phone under 20k")
        if (query.startsWith("google ")) {
            val searchTerm = query.substring(7).trim()
            val webIntent = Intent(Intent.ACTION_VIEW, Uri.parse("https://www.google.com/search?q=" + Uri.encode(searchTerm))).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            try {
                startActivity(webIntent)
            } catch (e: Exception) {
                showToastOnMainThread("Could not open browser for search.")
            }
            restartContinuousListening()
            return
        }

        // 8. HARDWARE ACCESSORY CONTROLS
        if (query == "flashlight on") {
            toggleFlashlight(true)
            restartContinuousListening()
            return
        }
        if (query == "flashlight off") {
            toggleFlashlight(false)
            restartContinuousListening()
            return
        }
        if (query == "volume up") {
            adjustVolume(true)
            restartContinuousListening()
            return
        }
        if (query == "volume down") {
            adjustVolume(false)
            restartContinuousListening()
            return
        }
        if (query == "mute") {
            muteVolume()
            restartContinuousListening()
            return
        }

        // 9. DYNAMIC OFFLINE LEARNING MACRO LOOKUP
        val learnedCmd = learningRepository.getCommandForTrigger(query)
        if (learnedCmd != null) {
            Log.d(TAG, "Offline custom learned command matched: ${learnedCmd.triggerPhrase}")
            executeLearnedCommand(learnedCmd)
            restartContinuousListening()
            return
        }

        // 10. CLOUD AI INQUIRY FALLBACK (Fallback questions like "What is distance to Sun?")
        processOnlineAiQuery(command)
    }

    private fun executeLearnedCommand(cmd: LearnedCommand) {
        showToastOnMainThread("Migi custom trigger: ${cmd.triggerPhrase}")
        when (cmd.actionType) {
            LearnedCommand.ACTION_LAUNCH_APP -> launchAppByName(cmd.parameter)
            LearnedCommand.ACTION_CLICK_TEXT -> executeOnAccessibility { it.triggerClick(cmd.parameter) }
            LearnedCommand.ACTION_TYPE_TEXT -> executeOnAccessibility { it.triggerType(cmd.parameter) }
            LearnedCommand.ACTION_SCROLL_DOWN -> executeOnAccessibility { it.triggerScroll(true) }
            LearnedCommand.ACTION_SCROLL_UP -> executeOnAccessibility { it.triggerScroll(false) }
            LearnedCommand.ACTION_GLOBAL_HOME -> executeOnAccessibility { it.triggerHome() }
            LearnedCommand.ACTION_GLOBAL_BACK -> executeOnAccessibility { it.triggerBack() }
        }
    }

    private fun executeOnAccessibility(action: (MigiAccessibilityService) -> Unit) {
        val service = MigiAccessibilityService.getInstance()
        if (service != null) {
            action(service)
        } else {
            showToastOnMainThread("Please enable Accessibility permission!")
        }
    }

    private fun launchAppByName(appName: String) {
        val launchIntent = packageManager.getLaunchIntentForPackage(appName)
        if (launchIntent != null) {
            startActivity(launchIntent)
        } else {
            try {
                for (ai in packageManager.getInstalledApplications(0)) {
                    val label = packageManager.getApplicationLabel(ai).toString().lowercase()
                    if (label.contains(appName.lowercase())) {
                        val smartLaunch = packageManager.getLaunchIntentForPackage(ai.packageName)
                        if (smartLaunch != null) {
                            startActivity(smartLaunch)
                            return
                        }
                    }
                }
                showToastOnMainThread("Could not find app: $appName")
            } catch (e: Exception) {
                Log.e(TAG, "Launch error: ${e.message}")
            }
        }
    }

    private fun toggleFlashlight(turnOn: Boolean) {
        val cameraManager = getSystemService(Context.CAMERA_SERVICE) as? CameraManager
        try {
            val cameraId = cameraManager?.cameraIdList?.get(0)
            if (cameraId != null) {
                cameraManager.setTorchMode(cameraId, turnOn)
            }
        } catch (e: CameraAccessException) {
            Log.e(TAG, "Camera Access Error: ${e.message}")
        }
    }

    private fun adjustVolume(up: Boolean) {
        val audioManager = getSystemService(Context.AUDIO_SERVICE) as? AudioManager
        if (audioManager != null) {
            val current = audioManager.getStreamVolume(AudioManager.STREAM_MUSIC)
            val max = audioManager.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
            var step = max / 10
            if (step == 0) step = 1
            var next = if (up) current + step else current - step
            if (next > max) next = max
            if (next < 0) next = 0
            audioManager.setStreamVolume(AudioManager.STREAM_MUSIC, next, AudioManager.FLAG_SHOW_UI)
        }
    }

    private fun muteVolume() {
        val audioManager = getSystemService(Context.AUDIO_SERVICE) as? AudioManager
        audioManager?.setStreamVolume(AudioManager.STREAM_MUSIC, 0, AudioManager.FLAG_SHOW_UI)
    }

    // --- NEW: CONNECTION LOGIC FOR REMOTE PC LINKING ---
    private fun connectToPcRelayServer() {
        Thread {
            val relayHost = prefs.getString("pc_relay_host", "3.238.163.14") ?: "3.238.163.14"
            val relayPort = prefs.getInt("pc_relay_port", 9091)
            val linkCode = prefs.getString("pc_link_code", "MIGI77") ?: "MIGI77"

            try {
                pcSocket = Socket(relayHost, relayPort)
                socketWriter = PrintWriter(pcSocket!!.getOutputStream(), true)
                socketReader = BufferedReader(InputStreamReader(pcSocket!!.getInputStream()))

                // Authenticate phone client under custom link code
                val registerPayload = JSONObject().apply {
                    put("type", "register_phone")
                    put("code", linkCode)
                }
                socketWriter?.println(registerPayload.toString())

                // Listen for PC companion return execution answers real-time
                var responseLine: String?
                while (socketReader?.readLine().also { responseLine = it } != null) {
                    if (responseLine != null) {
                        handleRelayServerResponse(responseLine!!)
                    }
                }
            } catch (e: Exception) {
                Log.e(TAG, "Error connecting to Migi PC Relay: ${e.message}")
                // Retry pairing in 15 seconds
                socketHandler.postDelayed({ connectToPcRelayServer() }, 15000)
            }
        }.start()
    }

    private fun handleRelayServerResponse(response: String) {
        try {
            val obj = JSONObject(response)
            if ("outcome" == obj.optString("status")) {
                val outcomeMsg = obj.optString("message")
                showToastOnMainThread("PC: $outcomeMsg")
                // Speak PC results out loud via TTS (e.g. "PC files list returned: file1, file2")
                speakResponse(outcomeMsg)
            }
        } catch (e: Exception) {
            e.printStackTrace()
        }
    }

    private fun sendPayloadToPcRelay(pcCommand: String) {
        val linkCode = prefs.getString("pc_link_code", "MIGI77") ?: "MIGI77"
        Thread {
            try {
                if (socketWriter != null && pcSocket?.isConnected == true) {
                    val payload = JSONObject().apply {
                        put("type", "phone_command")
                        put("code", linkCode)
                        put("command", pcCommand)
                    }
                    socketWriter?.println(payload.toString())
                    showToastOnMainThread("Sending remote request to PC...")
                } else {
                    showToastOnMainThread("Error: Linked PC companion is currently offline.")
                    speakResponse("Your computer companion is currently disconnected or offline.")
                    // Re-attempt connecting
                    connectToPcRelayServer()
                }
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }.start()
    }

    private fun processOnlineAiQuery(spokenQuery: String) {
        val provider = prefs.getString("active_provider", "gemini") ?: "gemini"
        val apiKey = prefs.getString("${provider}_key", "") ?: ""

        if (TextUtils.isEmpty(apiKey)) {
            speakResponse("Please configure your API key for $provider inside the Migi app.")
            restartContinuousListening()
            return
        }

        showToastOnMainThread("Querying Migi AI ($provider)...")

        if ("deepseek" == provider) {
            queryDeepSeek(apiKey, spokenQuery)
        } else {
            queryGemini(apiKey, spokenQuery)
        }
    }

    private fun queryGemini(apiKey: String, queryText: String) {
        val url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key=$apiKey"
        val jsonPayload = "{\"contents\":[{\"parts\":[{\"text\":\"${sanitizeJson(queryText)}\"}]}]}"

        val mediaType = "application/json; charset=utf-8".toMediaTypeOrNull()
        val body = RequestBody.create(mediaType, jsonPayload)

        val request = Request.Builder().url(url).post(body).build()

        httpClient.newCall(request).enqueue(object : Callback {
            override fun onFailure(call: Call, e: java.io.IOException) {
                speakResponse("Migi could not connect to Gemini.")
                restartContinuousListening()
            }

            override fun onResponse(call: Call, response: Response) {
                if (response.isSuccessful) {
                    val respStr = response.body?.string() ?: ""
                    try {
                        val reply = parseGeminiReply(respStr)
                        speakResponse(reply)
                    } catch (e: Exception) {
                        speakResponse("Migi had trouble reading Gemini's answer.")
                    }
                } else {
                    speakResponse("Gemini API returned an error. Check your key.")
                }
                restartContinuousListening()
            }
        })
    }

    private fun parseGeminiReply(json: String): String {
        return try {
            val responseObj = JSONObject(json)
            val candidates = responseObj.getJSONArray("candidates")
            if (candidates.length() > 0) {
                val content = candidates.getJSONObject(0).getJSONObject("content")
                val parts = content.getJSONArray("parts")
                if (parts.length() > 0) {
                    return parts.getJSONObject(0).getString("text")
                }
            }
            "I received a response from Gemini, but could not read the text."
        } catch (e: Exception) {
            "I received an unreadable answer from Gemini."
        }
    }

    private fun queryDeepSeek(apiKey: String, queryText: String) {
        val url = "https://api.deepseek.com/v1/chat/completions"
        val jsonPayload = "{\"model\": \"deepseek-chat\", \"messages\": [{\"role\": \"user\", \"content\": \"${sanitizeJson(queryText)}\"}], \"temperature\": 0.7}"

        val mediaType = "application/json; charset=utf-8".toMediaTypeOrNull()
        val body = RequestBody.create(mediaType, jsonPayload)

        val request = Request.Builder()
            .url(url)
            .addHeader("Authorization", "Bearer $apiKey")
            .post(body)
            .build()

        httpClient.newCall(request).enqueue(object : Callback {
            override fun onFailure(call: Call, e: java.io.IOException) {
                speakResponse("Migi could not connect to DeepSeek.")
                restartContinuousListening()
            }

            override fun onResponse(call: Call, response: Response) {
                if (response.isSuccessful) {
                    val respStr = response.body?.string() ?: ""
                    try {
                        val reply = parseDeepSeekReply(respStr)
                        speakResponse(reply)
                    } catch (e: Exception) {
                        speakResponse("Migi had trouble reading DeepSeek's answer.")
                    }
                } else {
                    speakResponse("DeepSeek API returned an error. Check your key.")
                }
                restartContinuousListening()
            }
        })
    }

    private fun parseDeepSeekReply(json: String): String {
        return try {
            val responseObj = JSONObject(json)
            val choices = responseObj.getJSONArray("choices")
            if (choices.length() > 0) {
                val message = choices.getJSONObject(0).getJSONObject("message")
                return message.getString("content")
            }
            "I received a response from DeepSeek, but could not read the text."
        } catch (e: Exception) {
            "I received an unreadable answer from DeepSeek."
        }
    }

    private fun sanitizeJson(raw: String?): String {
        if (raw == null) return ""
        return raw.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", "\\n")
    }

    private fun speakResponse(text: String) {
        tts?.speak(text, TextToSpeech.QUEUE_FLUSH, null, null)
    }

    private fun showToastOnMainThread(text: String) {
        Handler(Looper.getMainLooper()).post {
            Toast.makeText(applicationContext, text, Toast.LENGTH_SHORT).show()
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        running = false
        isDestroyed = true

        speechRestartHandler.removeCallbacksAndMessages(null)
        speechRecognizer?.destroy()
        tts?.stop()
        tts?.shutdown()

        if (wakeLock?.isHeld == true) {
            wakeLock?.release()
        }

        try {
            pcSocket?.close()
        } catch (e: Exception) {
            e.printStackTrace()
        }

        try {
            unregisterReceiver(bubbleReceiver)
        } catch (e: Exception) {
            Log.d(TAG, "Receiver not registered or already unregistered.")
        }
    }
}
