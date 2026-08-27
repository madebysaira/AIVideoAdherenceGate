"""stdlib unittest suite using ffmpeg-generated synthetic clips."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adherencegate import checks
from adherencegate.frames import extract_frames, load_gray_files, audio_rms_windows
from adherencegate.probe import probe

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"


def _run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def make_static(path):
    cmd = [FFMPEG, "-y", "-f", "lavfi", "-i", "color=c=blue:s=128x128:d=2", path]
    r = _run(cmd)
    if r.returncode != 0:
        raise RuntimeError(r.stderr)


def make_motion(path):
    # testsrc panned horizontally over time => genuine frame-to-frame motion
    cmd = [
        FFMPEG,
        "-y",
        "-f",
        "lavfi",
        "-i",
        "testsrc=size=320x128:rate=15:duration=2",
        "-vf",
        "crop=128:128:x='n*8':y=0,format=yuv420p",
        path,
    ]
    r = _run(cmd)
    if r.returncode != 0:
        raise RuntimeError(r.stderr)


def make_morph(path):
    # long static blue run, then a hard cut to static red => a single-frame spike
    # over a near-zero baseline (so the ratio clearly exceeds MORPH_SPIKE_MULT).
    cmd = [
        FFMPEG,
        "-y",
        "-f",
        "lavfi",
        "-i",
        "color=c=blue:s=128x128:r=30:d=1.5",
        "-f",
        "lavfi",
        "-i",
        "color=c=white:s=128x128:r=30:d=0.5",
        "-filter_complex",
        "[0][1]concat=n=2:v=1[a]",
        "-map",
        "[a]",
        path,
    ]
    r = _run(cmd)
    if r.returncode != 0:
        raise RuntimeError(r.stderr)


def make_nosync(path):
    # motion but silent (no audio)
    make_motion(path)


class TestChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmpdir = tempfile.mkdtemp(prefix="adherencegate_test_")
        cls.static = os.path.join(cls.tmpdir, "static.mp4")
        cls.motion = os.path.join(cls.tmpdir, "motion.mp4")
        cls.morph = os.path.join(cls.tmpdir, "morph.mp4")
        cls.nosync = os.path.join(cls.tmpdir, "nosync.mp4")
        make_static(cls.static)
        make_motion(cls.motion)
        make_morph(cls.morph)
        make_nosync(cls.nosync)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmpdir, ignore_errors=True)

    def _gray_for(self, path):
        d = tempfile.mkdtemp(prefix="adherencegate_frames_")
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        extract_frames(path, d, count=24)
        return load_gray_files(d)

    def test_probe_motion_width(self):
        info = probe(self.motion)
        self.assertEqual(info.width, 128)

    def test_probe_has_streams(self):
        info = probe(self.static)
        self.assertIsNotNone(info.duration)
        self.assertIsNotNone(info.codec_name)

    def test_motion_health_static(self):
        gray = self._gray_for(self.static)
        result = checks.motion_health(gray)
        self.assertEqual(result["status"], "STATIC")
        self.assertIn(result["severity"], ("fail", "warn"))

    def test_motion_health_motion_ok(self):
        gray = self._gray_for(self.motion)
        result = checks.motion_health(gray)
        self.assertEqual(result["status"], "OK")

    def test_morph_drift_spike(self):
        gray = self._gray_for(self.morph)
        result = checks.morph_drift(gray)
        self.assertEqual(result["status"], "SPIKE")

    def test_lipsync_no_audio(self):
        gray = self._gray_for(self.nosync)
        media = probe(self.nosync)
        result = checks.lipsync_health(media, [], gray, None)
        self.assertEqual(result["status"], "NO_AUDIO")

    def test_mean_diff_identical(self):
        a = [100] * 100
        self.assertEqual(checks.mean_diff(a, a), 0.0)

    def test_mean_diff_value(self):
        a = [0] * 4
        b = [10, 20, 30, 40]
        self.assertEqual(checks.mean_diff(a, b), 25.0)

    def test_audio_rms_windows_no_audio(self):
        self.assertEqual(audio_rms_windows(self.motion), [])

    def test_cli_smoke(self):
        cli = [sys.executable, "-m", "adherencegate.cli", self.motion, "--json"]
        r = _run(cli)
        self.assertIn(r.returncode, (0, 1, 2))
        self.assertTrue(r.stdout.strip())


if __name__ == "__main__":
    unittest.main()