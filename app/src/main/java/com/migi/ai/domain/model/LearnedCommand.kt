package com.migi.ai.domain.model

/**
 * Represents a custom offline voice command learned by Migi.
 */
data class LearnedCommand(
    val triggerPhrase: String,
    val actionType: String, // LAUNCH_APP, CLICK_TEXT, TYPE_TEXT, SCROLL, SYSTEM
    val parameter: String   // Name of app, text to click, text to type, or direction
) {
    companion object {
        const val ACTION_LAUNCH_APP = "LAUNCH_APP"
        const val ACTION_CLICK_TEXT = "CLICK_TEXT"
        const val ACTION_TYPE_TEXT = "TYPE_TEXT"
        const val ACTION_SCROLL_DOWN = "SCROLL_DOWN"
        const val ACTION_SCROLL_UP = "SCROLL_UP"
        const val ACTION_GLOBAL_HOME = "GLOBAL_HOME"
        const val ACTION_GLOBAL_BACK = "GLOBAL_BACK"
    }
}
