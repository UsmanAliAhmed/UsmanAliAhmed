package com.migi.ai

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.SharedPreferences
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.text.TextUtils
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import com.migi.ai.data.repository.LearningRepositoryImpl
import com.migi.ai.domain.model.LearnedCommand
import com.migi.ai.domain.repository.LearningRepository

class MainActivity : ComponentActivity() {

    private val PERMISSION_REQUEST_MIC = 100
    private lateinit var prefs: SharedPreferences
    private lateinit var learningRepository: LearningRepository

    private var isAccessibilityEnabledState by mutableStateOf(false)
    private var isMicGrantedState by mutableStateOf(false)
    private var isOverlayAllowedState by mutableStateOf(false)
    private var isBgListeningState by mutableStateOf(false)
    private var isFloatingState by mutableStateOf(false)

    // Standard static ULong hex colors for absolute compilation safety on all Jetpack Compose versions
    private val colorGold = Color(0xFFD4AF37UL)
    private val colorBlackBg = Color(0xFF121212UL)
    private val colorCardBg = Color(0xFF1E1E1EUL)
    private val colorCommandBg = Color(0xFF252525UL)
    private val colorGreyText = Color(0xFFB0B0B0UL)
    private val colorGreenOk = Color(0xFF4CAF50UL)
    private val colorRedErr = Color(0xFFFF4F4FUL)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        prefs = getSharedPreferences("migi_prefs", Context.MODE_PRIVATE)
        learningRepository = LearningRepositoryImpl(this)

        setContent {
            MigiAITheme {
                MigiDashboardScreen()
            }
        }
    }

    override fun onResume() {
        super.onResume()
        updatePermissionStates()
    }

    private fun updatePermissionStates() {
        isAccessibilityEnabledState = isAccessibilityServiceEnabled()
        isMicGrantedState = hasMicPermission()
        isOverlayAllowedState = hasOverlayPermission()
        isBgListeningState = MigiForegroundService.isRunning()
        isFloatingState = MigiFloatingBubbleService.isRunning()
    }

    private fun isAccessibilityServiceEnabled(): Boolean {
        val prefString = Settings.Secure.getString(contentResolver, Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES)
        return !TextUtils.isEmpty(prefString) && prefString.contains("$packageName/${MigiAccessibilityService::class.java.name}")
    }

    private fun hasMicPermission(): Boolean {
        return ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
    }

    private fun hasOverlayPermission(): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            Settings.canDrawOverlays(this)
        } else {
            true
        }
    }

    private fun openAccessibilitySettings() {
        startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
        Toast.makeText(this, "Find 'Migi AI' in the accessibility list and enable it.", Toast.LENGTH_LONG).show()
    }

    private fun requestMicPermission() {
        ActivityCompat.requestPermissions(this, arrayOf(Manifest.permission.RECORD_AUDIO), PERMISSION_REQUEST_MIC)
    }

    private fun requestOverlayPermission() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            val intent = Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName"))
            startActivity(intent)
        }
    }

    private fun toggleBackgroundService(enable: Boolean) {
        val serviceIntent = Intent(this, MigiForegroundService::class.java)
        if (enable) {
            if (hasMicPermission() && isAccessibilityServiceEnabled()) {
                ContextCompat.startForegroundService(this, serviceIntent)
                isBgListeningState = true
            } else {
                Toast.makeText(this, "Please grant Microphone & Accessibility permissions first!", Toast.LENGTH_LONG).show()
            }
        } else {
            stopService(serviceIntent)
            isBgListeningState = false
        }
    }

    private fun toggleFloatingService(enable: Boolean) {
        val serviceIntent = Intent(this, MigiFloatingBubbleService::class.java)
        if (enable) {
            if (hasOverlayPermission()) {
                startService(serviceIntent)
                isFloatingState = true
            } else {
                requestOverlayPermission()
            }
        } else {
            stopService(serviceIntent)
            isFloatingState = false
        }
    }

    @Composable
    fun MigiDashboardScreen() {
        val context = LocalContext.current
        var activeProvider by remember { mutableStateOf(prefs.getString("active_provider", "gemini") ?: "gemini") }
        var geminiKey by remember { mutableStateOf(prefs.getString("gemini_key", "") ?: "") }
        var deepseekKey by remember { mutableStateOf(prefs.getString("deepseek_key", "") ?: "") }

        var pcRelayHost by remember { mutableStateOf(prefs.getString("pc_relay_host", "3.238.163.14") ?: "3.238.163.14") }
        var pcRelayPort by remember { mutableStateOf(prefs.getInt("pc_relay_port", 9091).toString()) }
        var pcLinkCode by remember { mutableStateOf(prefs.getString("pc_link_code", "MIGI77") ?: "MIGI77") }

        var learnedCommands by remember { mutableStateOf(learningRepository.getAllCommands()) }
        var inputTrigger by remember { mutableStateOf("") }
        var inputAction by remember { mutableStateOf(LearnedCommand.ACTION_CLICK_TEXT) }
        var inputParam by remember { mutableStateOf("") }

        val actionOptions = listOf(
            LearnedCommand.ACTION_CLICK_TEXT to "Click On-Screen Text",
            LearnedCommand.ACTION_TYPE_TEXT to "Type Custom Text",
            LearnedCommand.ACTION_LAUNCH_APP to "Launch Installed App",
            LearnedCommand.ACTION_SCROLL_DOWN to "Scroll Screen Down",
            LearnedCommand.ACTION_SCROLL_UP to "Scroll Screen Up",
            LearnedCommand.ACTION_GLOBAL_HOME to "Navigate Home",
            LearnedCommand.ACTION_GLOBAL_BACK to "Navigate Back"
        )

        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .background(colorBlackBg)
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(20.dp)
        ) {
            item {
                Column(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalAlignment = Alignment.CenterHorizontally
                ) {
                    Image(
                        painter = painterResource(id = R.drawable.logo),
                        contentDescription = "Migi Logo",
                        contentScale = ContentScale.Fit,
                        modifier = Modifier
                            .size(130.dp)
                            .clip(RoundedCornerShape(65.dp))
                            .border(2.dp, colorGold, RoundedCornerShape(65.dp))
                    )
                    Spacer(modifier = Modifier.height(10.dp))
                    Text(
                        text = "MIGI VOICE AI",
                        color = colorGold,
                        fontSize = 26.sp,
                        fontWeight = FontWeight.Bold,
                        letterSpacing = 2.sp
                    )
                    Text(
                        text = "Royal Hands-Free Assistant",
                        color = colorGreyText,
                        fontSize = 13.sp
                    )
                }
            }

            // System Permissions
            item {
                Card(
                    colors = CardDefaults.cardColors(containerColor = colorCardBg),
                    shape = RoundedCornerShape(12.dp)
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp),
                        verticalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        Text(
                            text = "System Permissions Setup",
                            color = colorGold,
                            fontWeight = FontWeight.Bold,
                            fontSize = 16.sp
                        )

                        PermissionRow(
                            label = "Accessibility Service",
                            status = if (isAccessibilityEnabledState) "Active" else "Disabled",
                            statusColor = if (isAccessibilityEnabledState) colorGreenOk else colorRedErr,
                            buttonText = "Enable",
                            showButton = !isAccessibilityEnabledState,
                            onClick = { openAccessibilitySettings() }
                        )

                        Box(modifier = Modifier.fillMaxWidth().height(1.dp).background(colorGold.copy(alpha = 0.2f)))

                        PermissionRow(
                            label = "Microphone Access",
                            status = if (isMicGrantedState) "Granted" else "Denied",
                            statusColor = if (isMicGrantedState) colorGreenOk else colorRedErr,
                            buttonText = "Grant",
                            showButton = !isMicGrantedState,
                            onClick = { requestMicPermission() }
                        )

                        Box(modifier = Modifier.fillMaxWidth().height(1.dp).background(colorGold.copy(alpha = 0.2f)))

                        PermissionRow(
                            label = "Floating Bubble Overlay",
                            status = if (isOverlayAllowedState) "Allowed" else "Disallowed",
                            statusColor = if (isOverlayAllowedState) colorGreenOk else colorRedErr,
                            buttonText = "Allow",
                            showButton = !isOverlayAllowedState,
                            onClick = { requestOverlayPermission() }
                        )
                    }
                }
            }

            // Active Service Controllers
            item {
                Card(
                    colors = CardDefaults.cardColors(containerColor = colorCardBg),
                    shape = RoundedCornerShape(12.dp)
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp),
                        verticalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        Text(
                            text = "Migi AI Active Controllers",
                            color = colorGold,
                            fontWeight = FontWeight.Bold,
                            fontSize = 16.sp
                        )

                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column {
                                Text("Always listening for 'MIGI'", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                                Text(
                                    text = if (isBgListeningState) "Status: Listening..." else "Status: Stopped",
                                    color = if (isBgListeningState) colorGreenOk else colorRedErr,
                                    fontSize = 12.sp
                                )
                            }
                            Switch(
                                checked = isBgListeningState,
                                onCheckedChange = { toggleBackgroundService(it) },
                                colors = SwitchDefaults.colors(
                                    checkedThumbColor = colorGold,
                                    checkedTrackColor = colorGold.copy(alpha = 0.4f)
                                )
                            )
                        }

                        Box(modifier = Modifier.fillMaxWidth().height(1.dp).background(colorGold.copy(alpha = 0.2f)))

                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column {
                                Text("Floating Bubble Helper", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                                Text(
                                    text = if (isFloatingState) "Status: Visible" else "Status: Hidden",
                                    color = if (isFloatingState) colorGreenOk else colorRedErr,
                                    fontSize = 12.sp
                                )
                            }
                            Switch(
                                checked = isFloatingState,
                                onCheckedChange = { toggleFloatingService(it) },
                                colors = SwitchDefaults.colors(
                                    checkedThumbColor = colorGold,
                                    checkedTrackColor = colorGold.copy(alpha = 0.4f)
                                )
                            )
                        }
                    }
                }
            }

            // Companion PC Remote Link
            item {
                Card(
                    colors = CardDefaults.cardColors(containerColor = colorCardBg),
                    shape = RoundedCornerShape(12.dp)
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp),
                        verticalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        Text(
                            text = "PC Companion Remote Link",
                            color = colorGold,
                            fontWeight = FontWeight.Bold,
                            fontSize = 16.sp
                        )

                        Text(
                            text = "Link your PC to manage files and control it from any location, Wi-Fi, or mobile data! Enter same link code on both devices.",
                            color = colorGreyText,
                            fontSize = 12.sp
                        )

                        OutlinedTextField(
                            value = pcLinkCode,
                            onValueChange = { pcLinkCode = it },
                            label = { Text("6-Digit Remote Link Code") },
                            colors = OutlinedTextFieldDefaults.colors(
                                focusedBorderColor = colorGold,
                                focusedLabelColor = colorGold,
                                focusedTextColor = Color.White,
                                unfocusedTextColor = Color.White,
                                unfocusedLabelColor = colorGreyText
                            ),
                            modifier = Modifier.fillMaxWidth()
                        )

                        OutlinedTextField(
                            value = pcRelayHost,
                            onValueChange = { pcRelayHost = it },
                            label = { Text("Relay Server Address (Public)") },
                            colors = OutlinedTextFieldDefaults.colors(
                                focusedBorderColor = colorGold,
                                focusedLabelColor = colorGold,
                                focusedTextColor = Color.White,
                                unfocusedTextColor = Color.White,
                                unfocusedLabelColor = colorGreyText
                            ),
                            modifier = Modifier.fillMaxWidth()
                        )

                        OutlinedTextField(
                            value = pcRelayPort,
                            onValueChange = { pcRelayPort = it },
                            label = { Text("Relay Port") },
                            colors = OutlinedTextFieldDefaults.colors(
                                focusedBorderColor = colorGold,
                                focusedLabelColor = colorGold,
                                focusedTextColor = Color.White,
                                unfocusedTextColor = Color.White,
                                unfocusedLabelColor = colorGreyText
                            ),
                            modifier = Modifier.fillMaxWidth()
                        )

                        Button(
                            onClick = {
                                val portInt = pcRelayPort.toIntOrNull() ?: 9091
                                prefs.edit().apply {
                                    putString("pc_link_code", pcLinkCode.trim().uppercase())
                                    putString("pc_relay_host", pcRelayHost.trim())
                                    putInt("pc_relay_port", portInt)
                                    apply()
                                }
                                Toast.makeText(context, "PC Link Config Saved! Please restart background listening to connect.", Toast.LENGTH_LONG).show()
                                if (isBgListeningState) {
                                    toggleBackgroundService(false)
                                    toggleBackgroundService(true)
                                }
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = colorGold),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text("Save & Link PC Companion", color = colorBlackBg, fontWeight = FontWeight.Bold)
                        }
                    }
                }
            }

            // Learning Console
            item {
                Card(
                    colors = CardDefaults.cardColors(containerColor = colorCardBg),
                    shape = RoundedCornerShape(12.dp)
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp),
                        verticalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        Text(
                            text = "Migi AI Learning Console",
                            color = colorGold,
                            fontWeight = FontWeight.Bold,
                            fontSize = 16.sp
                        )

                        Text(
                            text = "Teach Migi custom macro commands offline! Input your spoken phrase and what action Migi should execute.",
                            color = colorGreyText,
                            fontSize = 12.sp
                        )

                        OutlinedTextField(
                            value = inputTrigger,
                            onValueChange = { inputTrigger = it },
                            label = { Text("When I say... (e.g. 'open my chat')") },
                            colors = OutlinedTextFieldDefaults.colors(
                                focusedBorderColor = colorGold,
                                focusedLabelColor = colorGold,
                                focusedTextColor = Color.White,
                                unfocusedTextColor = Color.White,
                                unfocusedLabelColor = colorGreyText
                            ),
                            modifier = Modifier.fillMaxWidth()
                        )

                        Text("Migi should do this action:", color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                        Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            actionOptions.forEach { option ->
                                Row(
                                    verticalAlignment = Alignment.CenterVertically,
                                    modifier = Modifier.fillMaxWidth()
                                ) {
                                    RadioButton(
                                        selected = inputAction == option.first,
                                        onClick = { inputAction = option.first },
                                        colors = RadioButtonDefaults.colors(selectedColor = colorGold)
                                    )
                                    Text(option.second, color = Color.White, fontSize = 13.sp)
                                }
                            }
                        }

                        if (inputAction == LearnedCommand.ACTION_LAUNCH_APP ||
                            inputAction == LearnedCommand.ACTION_CLICK_TEXT ||
                            inputAction == LearnedCommand.ACTION_TYPE_TEXT
                        ) {
                            val hint = when (inputAction) {
                                LearnedCommand.ACTION_LAUNCH_APP -> "App name (e.g. 'whatsapp')"
                                LearnedCommand.ACTION_CLICK_TEXT -> "Text of the button to click (e.g. 'send')"
                                else -> "Text message to type"
                            }
                            OutlinedTextField(
                                value = inputParam,
                                onValueChange = { inputParam = it },
                                label = { Text(hint) },
                                colors = OutlinedTextFieldDefaults.colors(
                                    focusedBorderColor = colorGold,
                                    focusedLabelColor = colorGold,
                                    focusedTextColor = Color.White,
                                    unfocusedTextColor = Color.White,
                                    unfocusedLabelColor = colorGreyText
                                ),
                                modifier = Modifier.fillMaxWidth()
                            )
                        }

                        Button(
                            onClick = {
                                if (inputTrigger.trim().isEmpty()) {
                                    Toast.makeText(context, "Please enter a voice trigger!", Toast.LENGTH_SHORT).show()
                                } else {
                                    val cmd = LearnedCommand(
                                        triggerPhrase = inputTrigger.trim().lowercase(),
                                        actionType = inputAction,
                                        parameter = inputParam.trim()
                                    )
                                    learningRepository.saveCommand(cmd)
                                    learnedCommands = learningRepository.getAllCommands()
                                    inputTrigger = ""
                                    inputParam = ""
                                    Toast.makeText(context, "Migi has successfully learned this command!", Toast.LENGTH_SHORT).show()
                                }
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = colorGold),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text("Teach Migi This Action", color = colorBlackBg, fontWeight = FontWeight.Bold)
                        }
                    }
                }
            }

            if (learnedCommands.isNotEmpty()) {
                item {
                    Text(
                        text = "Learned Custom Macro Commands",
                        color = colorGold,
                        fontWeight = FontWeight.Bold,
                        fontSize = 16.sp,
                        modifier = Modifier.padding(top = 8.dp)
                    )
                }

                items(learnedCommands) { cmd ->
                    Card(
                        colors = CardDefaults.cardColors(containerColor = colorCommandBg),
                        shape = RoundedCornerShape(8.dp),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(12.dp),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    text = "Say: \"${cmd.triggerPhrase}\"",
                                    color = colorGold,
                                    fontWeight = FontWeight.Bold,
                                    fontSize = 14.sp
                                )
                                Text(
                                    text = "Action: ${cmd.actionType}  " + if (cmd.parameter.isNotEmpty()) "(${cmd.parameter})" else "",
                                    color = Color.White,
                                    fontSize = 12.sp
                                )
                            }
                            IconButton(onClick = {
                                learningRepository.deleteCommand(cmd.triggerPhrase)
                                learnedCommands = learningRepository.getAllCommands()
                                Toast.makeText(context, "Command forgotten successfully.", Toast.LENGTH_SHORT).show()
                            }) {
                                Text("🗑", color = colorRedErr, fontSize = 18.sp)
                            }
                        }
                    }
                }
            }

            // Cloud AI Credentials
            item {
                Card(
                    colors = CardDefaults.cardColors(containerColor = colorCardBg),
                    shape = RoundedCornerShape(12.dp)
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp),
                        verticalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        Text(
                            text = "Cloud AI Credentials Setup",
                            color = colorGold,
                            fontWeight = FontWeight.Bold,
                            fontSize = 16.sp
                        )

                        Text("Select active provider for search questions:", color = Color.White, fontSize = 13.sp)
                        Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                RadioButton(
                                    selected = activeProvider == "gemini",
                                    onClick = { activeProvider = "gemini" },
                                    colors = RadioButtonDefaults.colors(selectedColor = colorGold)
                                )
                                Text("Google Gemini", color = Color.White, fontSize = 13.sp)
                            }
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                RadioButton(
                                    selected = activeProvider == "deepseek",
                                    onClick = { activeProvider = "deepseek" },
                                    colors = RadioButtonDefaults.colors(selectedColor = colorGold)
                                )
                                Text("DeepSeek", color = Color.White, fontSize = 13.sp)
                            }
                        }

                        OutlinedTextField(
                            value = geminiKey,
                            onValueChange = { geminiKey = it },
                            label = { Text("Google AI Studio Key") },
                            visualTransformation = PasswordVisualTransformation(),
                            colors = OutlinedTextFieldDefaults.colors(
                                focusedBorderColor = colorGold,
                                focusedLabelColor = colorGold,
                                focusedTextColor = Color.White,
                                unfocusedTextColor = Color.White,
                                unfocusedLabelColor = colorGreyText
                            ),
                            modifier = Modifier.fillMaxWidth()
                        )

                        OutlinedTextField(
                            value = deepseekKey,
                            onValueChange = { deepseekKey = it },
                            label = { Text("DeepSeek API Key") },
                            visualTransformation = PasswordVisualTransformation(),
                            colors = OutlinedTextFieldDefaults.colors(
                                focusedBorderColor = colorGold,
                                focusedLabelColor = colorGold,
                                focusedTextColor = Color.White,
                                unfocusedTextColor = Color.White,
                                unfocusedLabelColor = colorGreyText
                            ),
                            modifier = Modifier.fillMaxWidth()
                        )

                        Button(
                            onClick = {
                                prefs.edit().apply {
                                    putString("active_provider", activeProvider)
                                    putString("gemini_key", geminiKey.trim())
                                    putString("deepseek_key", deepseekKey.trim())
                                    apply()
                                }
                                Toast.makeText(context, "API Credentials Saved Successfully!", Toast.LENGTH_SHORT).show()
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = colorGold),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Text("Save Configurations", color = colorBlackBg, fontWeight = FontWeight.Bold)
                        }
                    }
                }
            }

            // Command Cheat Sheet
            item {
                Card(
                    colors = CardDefaults.cardColors(containerColor = colorCardBg),
                    shape = RoundedCornerShape(12.dp)
                ) {
                    Column(
                        modifier = Modifier.padding(16.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Text(
                            text = "Migi's System Commands",
                            color = colorGold,
                            fontWeight = FontWeight.Bold,
                            fontSize = 16.sp
                        )

                        Text("• \"go home\" - Navigate home screen", color = Color.White, fontSize = 12.sp)
                        Text("• \"go back\" - Navigate backwards", color = Color.White, fontSize = 12.sp)
                        Text("• \"show recents\" - Show multitasking apps", color = Color.White, fontSize = 12.sp)
                        Text("• \"open [App]\" - Launch any app on phone", color = Color.White, fontSize = 12.sp)
                        Text("• \"click [text]\" - Tap elements matching text", color = Color.White, fontSize = 12.sp)
                        Text("• \"type [content]\" - Input text into focused field", color = Color.White, fontSize = 12.sp)
                        Text("• \"press enter\" - Hits enter key input", color = Color.White, fontSize = 12.sp)
                        Text("• \"scroll down\" / \"scroll up\" - Scroll screen", color = Color.White, fontSize = 12.sp)
                        Text("• \"flashlight on\" / \"flashlight off\" - Trigger torch", color = Color.White, fontSize = 12.sp)
                        Text("• \"google [query]\" - Launches instant Google web search", color = Color.White, fontSize = 12.sp)
                        Text("• \"PC open [App/Website]\" - Remote open on PC", color = Color.White, fontSize = 12.sp)
                        Text("• \"PC type [text]\" - Remotely types keys on PC", color = Color.White, fontSize = 12.sp)
                        Text("• \"PC click\" / \"PC press enter\" - Mouse & keys on PC", color = Color.White, fontSize = 12.sp)
                        Text("• \"PC screenshot\" - Captures PC screen on phone", color = Color.White, fontSize = 12.sp)
                        Text("• \"PC files [path]\" - Reads PC directories on phone", color = Color.White, fontSize = 12.sp)
                        Text("• \"PC lock\" - Lock your remote PC instantly", color = Color.White, fontSize = 12.sp)
                    }
                }
            }
        }
    }

    @Composable
    fun PermissionRow(
        label: String,
        status: String,
        statusColor: Color,
        buttonText: String,
        showButton: Boolean,
        onClick: () -> Unit
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(modifier = Modifier.weight(1f)) {
                Text(label, color = Color.White, fontWeight = FontWeight.Bold, fontSize = 14.sp)
                Text("Status: $status", color = statusColor, fontSize = 12.sp)
            }
            if (showButton) {
                Button(
                    onClick = onClick,
                    colors = ButtonDefaults.buttonColors(containerColor = colorGold),
                    contentPadding = PaddingValues(horizontal = 14.dp, vertical = 0.dp),
                    modifier = Modifier.height(32.dp)
                ) {
                    Text(buttonText, color = colorBlackBg, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                }
            }
        }
    }

    @Composable
    fun MigiAITheme(content: @Composable () -> Unit) {
        MaterialTheme(
            colorScheme = darkColorScheme(
                primary = colorGold,
                secondary = Color(0xFFAA7C11UL),
                background = colorBlackBg
            ),
            content = content
        )
    }
}
