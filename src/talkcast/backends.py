"""Render-job manifests for open lip-sync backends.

TalkCast does not animate faces. It emits a job manifest per backend so a
GPU machine with that backend installed can render the talking head from
(portrait image + TTS audio). Command templates follow each project's
public README conventions; always check the upstream repo for current
flags and license terms before commercial use.
"""
from __future__ import annotations

BACKENDS = {
    "sadtalker": {
        "name": "SadTalker",
        "repo": "https://github.com/OpenTalker/SadTalker",
        "license": "Apache-2.0 (code); verify checkpoint terms upstream",
        "input": "single portrait image + driven audio",
        "strength": "expressive head pose + facial animation from one photo",
        "command_template": (
            "python inference.py --driven_audio {audio} "
            "--source_image {portrait} --result_dir {out_dir} "
            "--enhancer gfpgan"
        ),
    },
    "wav2lip": {
        "name": "Wav2Lip",
        "repo": "https://github.com/Rudrabha/Wav2Lip",
        "license": "research / non-commercial restrictions on released "
                   "weights; verify upstream before any commercial use",
        "input": "face video or image + driven audio",
        "strength": "accurate lip sync to arbitrary speech audio",
        "command_template": (
            "python inference.py --checkpoint_path checkpoints/wav2lip_gan.pth "
            "--face {portrait} --audio {audio} --outfile {out_dir}/wav2lip.mp4"
        ),
    },
    "musetalk": {
        "name": "MuseTalk",
        "repo": "https://github.com/TMElyralab/MuseTalk",
        "license": "MIT (code); verify model-weight terms upstream",
        "input": "portrait/video + driven audio, real-time capable",
        "strength": "real-time lip sync at 30+ fps on a suitable GPU",
        "command_template": (
            "python -m scripts.inference --inference_config {config} "
            "--result_dir {out_dir}"
        ),
    },
}


def backend_jobs(portrait: str, audio: str = "voice.wav",
                 out_dir: str = "renders") -> list[dict]:
    jobs = []
    for key, b in BACKENDS.items():
        jobs.append({
            "backend": key,
            "name": b["name"],
            "repo": b["repo"],
            "license_note": b["license"],
            "input": b["input"],
            "strength": b["strength"],
            "portrait_reference": portrait,
            "audio_input": audio,
            "requires": "NVIDIA GPU recommended; backend installed separately",
            "command": b["command_template"].format(
                audio=audio, portrait=portrait, out_dir=out_dir,
                config=f"{out_dir}/musetalk_config.yaml",
            ),
            "status": "manifest only - not executed by TalkCast",
        })
    return jobs
