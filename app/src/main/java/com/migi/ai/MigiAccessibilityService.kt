package com.migi.ai

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.content.Intent
import android.graphics.Path
import android.graphics.Rect
import android.os.Bundle
import android.util.Log
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

class MigiAccessibilityService : AccessibilityService() {

    companion object {
        private const val TAG = "MigiAccessibilityService"
        private var instance: MigiAccessibilityService? = null

        fun getInstance(): MigiAccessibilityService? = instance
    }

    override fun onServiceConnected() {
        super.onServiceConnected()
        Log.d(TAG, "Migi Accessibility Service Connected!")
        instance = this
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent) {
    }

    override fun onInterrupt() {
        Log.d(TAG, "Migi Accessibility Service Interrupted!")
    }

    override fun onUnbind(intent: Intent?): Boolean {
        instance = null
        return super.onUnbind(intent)
    }

    override fun onDestroy() {
        instance = null
        super.onDestroy()
    }

    // --- SYSTEM ACTIONS ---

    fun triggerBack() {
        performGlobalAction(GLOBAL_ACTION_BACK)
    }

    fun triggerHome() {
        performGlobalAction(GLOBAL_ACTION_HOME)
    }

    fun triggerNotifications() {
        performGlobalAction(GLOBAL_ACTION_NOTIFICATIONS)
    }

    fun triggerRecents() {
        performGlobalAction(GLOBAL_ACTION_RECENTS)
    }

    // --- INTERACTION & GESTURES ---

    fun triggerScroll(down: Boolean): Boolean {
        val rootNode = rootInActiveWindow ?: return false
        val result = findAndScroll(rootNode, down)
        rootNode.recycle()
        return result
    }

    private fun findAndScroll(node: AccessibilityNodeInfo?, down: Boolean): Boolean {
        if (node == null) return false

        if (node.isScrollable) {
            val action = if (down) {
                AccessibilityNodeInfo.ACTION_SCROLL_FORWARD
            } else {
                AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD
            }
            if (node.performAction(action)) {
                return true
            }
        }

        for (i in 0 until node.childCount) {
            val child = node.getChild(i)
            if (findAndScroll(child, down)) {
                child?.recycle()
                return true
            }
            child?.recycle()
        }
        return false
    }

    fun triggerClick(text: String): Boolean {
        val rootNode = rootInActiveWindow ?: return false
        val targets = mutableListOf<AccessibilityNodeInfo>()
        findNodesByText(rootNode, text.lowercase(), targets)

        if (targets.isEmpty()) {
            rootNode.recycle()
            Log.d(TAG, "No match found for click target: $text")
            return false
        }

        val targetNode = targets[0]
        val success = clickNodeOrCoordinates(targetNode)

        for (node in targets) {
            node.recycle()
        }
        rootNode.recycle()
        return success
    }

    private fun findNodesByText(
        node: AccessibilityNodeInfo?,
        lowercaseText: String,
        resultList: MutableList<AccessibilityNodeInfo>
    ) {
        if (node == null) return

        val nodeText = node.text
        val contentDesc = node.contentDescription

        if ((nodeText != null && nodeText.toString().lowercase().contains(lowercaseText)) ||
            (contentDesc != null && contentDesc.toString().lowercase().contains(lowercaseText))
        ) {
            resultList.add(AccessibilityNodeInfo.obtain(node))
        }

        for (i in 0 until node.childCount) {
            val child = node.getChild(i)
            findNodesByText(child, lowercaseText, resultList)
            child?.recycle()
        }
    }

    private fun clickNodeOrCoordinates(node: AccessibilityNodeInfo): Boolean {
        // Safe hierarchy climbing to click the nearest clickable parent
        var clickParent: AccessibilityNodeInfo? = AccessibilityNodeInfo.obtain(node)
        while (clickParent != null) {
            if (clickParent.isClickable) {
                if (clickParent.performAction(AccessibilityNodeInfo.ACTION_CLICK)) {
                    Log.d(TAG, "Successfully clicked node using ACTION_CLICK")
                    clickParent.recycle()
                    return true
                }
            }
            val parent = clickParent.parent
            clickParent.recycle()
            clickParent = parent
        }

        // Simulating physical tap gesture at layout coordinate center
        val bounds = Rect()
        node.getBoundsInScreen(bounds)
        val centerX = bounds.centerX()
        val centerY = bounds.centerY()

        if (centerX > 0 && centerY > 0) {
            Log.d(TAG, "Simulating physical gesture tap at: ($centerX, $centerY)")
            return simulateTap(centerX, centerY)
        }

        return false
    }

    private fun simulateTap(x: Int, y: Int): Boolean {
        val path = Path()
        path.moveTo(x.toFloat(), y.toFloat())

        val builder = GestureDescription.Builder()
        val stroke = GestureDescription.StrokeDescription(path, 0, 50)
        builder.addStroke(stroke)

        return dispatchGesture(builder.build(), null, null)
    }

    fun triggerType(text: String): Boolean {
        val rootNode = rootInActiveWindow ?: return false
        var focusedInput = findFocusedInput(rootNode)
        if (focusedInput == null) {
            focusedInput = findFirstEditable(rootNode)
        }

        var success = false
        if (focusedInput != null) {
            val arguments = Bundle()
            arguments.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, text)
            success = focusedInput.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT)
            focusedInput.recycle()
        }

        rootNode.recycle()
        return success
    }

    private fun findFocusedInput(node: AccessibilityNodeInfo?): AccessibilityNodeInfo? {
        if (node == null) return null

        if (node.isFocused && (node.isEditable || "android.widget.EditText" == node.className)) {
            return AccessibilityNodeInfo.obtain(node)
        }

        for (i in 0 until node.childCount) {
            val child = node.getChild(i)
            val found = findFocusedInput(child)
            child?.recycle()
            if (found != null) return found
        }
        return null
    }

    private fun findFirstEditable(node: AccessibilityNodeInfo?): AccessibilityNodeInfo? {
        if (node == null) return null

        if (node.isEditable || "android.widget.EditText" == node.className) {
            return AccessibilityNodeInfo.obtain(node)
        }

        for (i in 0 until node.childCount) {
            val child = node.getChild(i)
            val found = findFirstEditable(child)
            child?.recycle()
            if (found != null) return found
        }
        return null
    }

    fun triggerSwipeSide(rightToLeft: Boolean): Boolean {
        val bounds = Rect()
        val rootNode = rootInActiveWindow
        if (rootNode != null) {
            rootNode.getBoundsInScreen(bounds)
            rootNode.recycle()
        } else {
            bounds.set(0, 0, 1080, 2400)
        }

        val startY = bounds.centerY()
        val startX = if (rightToLeft) (bounds.right * 0.8).toInt() else (bounds.right * 0.2).toInt()
        val endX = if (rightToLeft) (bounds.right * 0.2).toInt() else (bounds.right * 0.8).toInt()

        val path = Path()
        path.moveTo(startX.toFloat(), startY.toFloat())
        path.lineTo(endX.toFloat(), startY.toFloat())

        val builder = GestureDescription.Builder()
        val stroke = GestureDescription.StrokeDescription(path, 0, 300)
        builder.addStroke(stroke)

        return dispatchGesture(builder.build(), null, null)
    }
}
