from RealtimeSTT import AudioToTextRecorder

if __name__ == "__main__":
    ears = AudioToTextRecorder(model="small.en", language="en", spinner=False)
    print("Say something...")
    print("Heard:", ears.text())