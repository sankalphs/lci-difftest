package com.example.notes

object Titles {
    fun short(s: String): String = s.split(' ').filter { it.isNotEmpty() }.joinToString("") { it.first().uppercase() }
}
