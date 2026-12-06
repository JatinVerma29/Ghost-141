
import re

STOP_WORDS = {
    "stop", "stopped", "enough", "quiet", "silence",
    "shut up", "pause", "ok stop", "okay stop",
    "stop it", "please stop", "stop speaking",
    "stop talking", "bas", "chup", "ruk jao",
    "\u092c\u0938", "\u091a\u0941\u092a",
    "\u0930\u0941\u0915 \u091c\u093e\u0913"
}

def normalize_command(text):
    return re.sub(r"\s+", " ", text.lower().strip(
        " \t\r\n.,!?;:\u0964\u061f"
    ))

def is_stop(text):
    return normalize_command(text) in STOP_WORDS

def response_language(text):
    if re.search(r"\b(?:in english|english please)\b", text, re.I):
        return "en"
    if re.search(r"\b(?:in hindi|hindi mein|hindi please)\b", text, re.I):
        return "hi"
    if re.search(r"[\u0900-\u097f]", text):
        return "hi"
    if re.search(r"\b(kya|kaise|batao|samjhao|tum|aap|mujhe|hai|hain|karo|karna)\b", text, re.I):
        return "hi"
    return "en"

def language_instruction(text):
    if response_language(text) == "hi":
        return (
            "Answer the latest request in Hindi using Devanagari script. "
            "If the transcript uses Urdu script, interpret it as Hindustani. "
            "Do not output Urdu script."
        )
    return (
        "Answer the latest request in English. "
        "Ignore the language of earlier conversation turns. "
        "Do not answer in Hindi or Urdu unless explicitly requested."
    )
