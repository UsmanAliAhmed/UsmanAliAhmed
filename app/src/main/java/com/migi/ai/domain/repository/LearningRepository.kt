package com.migi.ai.domain.repository

import com.migi.ai.domain.model.LearnedCommand

interface LearningRepository {
    fun saveCommand(command: LearnedCommand)
    fun getAllCommands(): List<LearnedCommand>
    fun deleteCommand(triggerPhrase: String)
    fun getCommandForTrigger(phrase: String): LearnedCommand?
}
