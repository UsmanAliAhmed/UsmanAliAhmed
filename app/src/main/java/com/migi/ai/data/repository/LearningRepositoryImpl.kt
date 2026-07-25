package com.migi.ai.data.repository

import android.content.Context
import android.content.SharedPreferences
import com.migi.ai.domain.model.LearnedCommand
import com.migi.ai.domain.repository.LearningRepository
import org.json.JSONArray
import org.json.JSONObject

class LearningRepositoryImpl(context: Context) : LearningRepository {

    private val prefs: SharedPreferences = context.getSharedPreferences("migi_learning_prefs", Context.MODE_PRIVATE)
    private val PREF_KEY_COMMANDS = "learned_commands"

    override fun saveCommand(command: LearnedCommand) {
        val commands = getAllCommands().toMutableList()
        // Remove existing command with same trigger phrase to prevent duplicates
        commands.removeAll { it.triggerPhrase.equals(command.triggerPhrase, ignoreCase = true) }
        commands.add(command)
        saveList(commands)
    }

    override fun getAllCommands(): List<LearnedCommand> {
        val jsonStr = prefs.getString(PREF_KEY_COMMANDS, null) ?: return getDefaultCommands()
        val list = mutableListOf<LearnedCommand>()
        try {
            val jsonArray = JSONArray(jsonStr)
            for (i in 0 until jsonArray.length()) {
                val obj = jsonArray.getJSONObject(i)
                list.add(
                    LearnedCommand(
                        triggerPhrase = obj.getString("phrase"),
                        actionType = obj.getString("type"),
                        parameter = obj.getString("param")
                    )
                )
            }
        } catch (e: Exception) {
            e.printStackTrace()
        }
        return list
    }

    override fun deleteCommand(triggerPhrase: String) {
        val commands = getAllCommands().toMutableList()
        commands.removeAll { it.triggerPhrase.equals(triggerPhrase, ignoreCase = true) }
        saveList(commands)
    }

    override fun getCommandForTrigger(phrase: String): LearnedCommand? {
        val cleanPhrase = phrase.lowercase().trim()
        return getAllCommands().find { cleanPhrase.contains(it.triggerPhrase.lowercase()) }
    }

    private fun saveList(commands: List<LearnedCommand>) {
        val jsonArray = JSONArray()
        for (cmd in commands) {
            val obj = JSONObject()
            obj.put("phrase", cmd.triggerPhrase)
            obj.put("type", cmd.actionType)
            obj.put("param", cmd.parameter)
            jsonArray.put(obj)
        }
        prefs.edit().putString(PREF_KEY_COMMANDS, jsonArray.toString()).apply()
    }

    private fun getDefaultCommands(): List<LearnedCommand> {
        // Return some handy default learned macro commands on first boot
        return listOf(
            LearnedCommand("send chat", LearnedCommand.ACTION_CLICK_TEXT, "send"),
            LearnedCommand("search now", LearnedCommand.ACTION_CLICK_TEXT, "search"),
            LearnedCommand("go back home", LearnedCommand.ACTION_GLOBAL_HOME, "")
        )
    }
}
