"""Text to Speech demo: a customer at the register, read aloud (needs internet in Scratch)."""

LINES = ["Pump four, please.", "And a coffee.", "Keep the change."]

with sprite("Customer"):
    @when_flag_clicked
    def talk():
        set_language("english")
        set_voice("tenor")
        for line in LINES:
            say(line)
            speak_and_wait(line)
        set_voice("kitten")
        speak(f"{len(LINES)} lines")
        say("")
        print("done")
