# NUMIDIA AI Studio
Experimental local command-line adapters. No engine or model is automatically downloaded.
Configure trusted absolute paths DZ_STAR_WHISPER_EXE (whisper.cpp CLI), DZ_STAR_WHISPER_MODEL (multilingual GGML weights), DZ_STAR_PIPER_EXE (Piper CLI), DZ_STAR_PIPER_MODEL (ONNX voice with matching JSON configuration).
Review binary hashes, model licenses and voice permissions before installation.
Transcribe: python -m server.studio transcribe input.wav --language fr
Speech: python -m server.studio speak "Bonjour" output.wav
Transcription accepts WAV up to 200 MiB and one hour; French, Arabic, English or automatic language detection. Actual accuracy depends on model and recording. Speech depends on installed voice language. Outputs never overwrite existing files.
The adapters do not invoke a shell or send audio to cloud services. External binaries must be trusted and outbound networking restricted at OS level for strict offline operation. Actual engine integration, GUI, video audio mixing and local image generation are not yet qualified.

## Visual tools
Set DZ_STAR_TESSERACT_EXE to a trusted Tesseract executable with installed fra, ara and eng language data. Run python -m server.studio ocr scan.png --language fra+ara+eng. Scanned PDFs require page rasterization separately.
Set DZ_STAR_SD_EXE to a trusted compatible stable-diffusion.cpp CLI and DZ_STAR_SD_MODEL to a reviewed compatible checkpoint. Run python -m server.local_images "illustration" output.png. Supported dimensions are 512, 768 and 1024 pixels. Actual model compatibility and quality require local qualification; no automatic download or cloud fallback. These are CLI adapters, not yet integrated in the web interface.
