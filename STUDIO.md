# NUMIDIA AI Studio
Experimental local command-line adapters. No engine or model is automatically downloaded.
Configure trusted absolute paths DZ_STAR_WHISPER_EXE (whisper.cpp CLI), DZ_STAR_WHISPER_MODEL (multilingual GGML weights), DZ_STAR_PIPER_EXE (Piper CLI), DZ_STAR_PIPER_MODEL (ONNX voice with matching JSON configuration).
Review binary hashes, model licenses and voice permissions before installation.
Transcribe: python -m server.studio transcribe input.wav --language fr
Speech: python -m server.studio speak "Bonjour" output.wav
Transcription accepts WAV up to 200 MiB and one hour; French, Arabic, English or automatic language detection. Actual accuracy depends on model and recording. Speech depends on installed voice language. Outputs never overwrite existing files.
The adapters do not invoke a shell or send audio to cloud services. External binaries must be trusted and outbound networking restricted at OS level for strict offline operation. Actual engine integration, GUI, video audio mixing and local image generation are not yet qualified.
