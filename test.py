from RealtimeTTS import TextToAudioStream, SystemEngine

# создаём объект синтезатора
tts = TextToAudioStream(engine=SystemEngine())

# говорим текст (он воспроизводится сразу)
tts.feed("Привет! Я твой голосовой ассистент JARVIS.")

# можно добавлять новые фразы подряд
tts.feed("Чем могу помочь сегодня?")
