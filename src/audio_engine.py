import numpy as np
import sounddevice as sd
import scipy.signal
from pydub import AudioSegment
import os

class AudioEngine:
    def __init__(self):
        self.filepath = None
        self.audio_data = None  # Float32 numpy array, shape (N, channels)
        self.sample_rate = 44100
        self.channels = 2

        self.position = 0
        self.chunk_size = 1024

        self.stream = None
        self.playing = False
        self.stop_event = False

        # 10-Band EQ Frequencies
        self.bands = [31, 62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
        self.gains = [0.0] * 10  # dB
        self.q = 1.414  # Bandwidth

        self.preamp_gain = 0.0 # dB

        # Store filter coefficients (SOS format) and states (zi)
        self.sos_filters = [None] * 10
        self.zi_states = [None] * 10
        self.update_all_filters()

        # Visualization Data
        self.current_magnitude = np.zeros(60) # For smooth visualizer

    def load_file(self, filepath):
        """Loads an audio file and converts it to a numpy array."""
        self.stop()
        try:
            if not os.path.exists(filepath):
                raise FileNotFoundError(f"File not found: {filepath}")

            # Load with pydub (handles mp3, wav, mp4, etc.)
            audio = AudioSegment.from_file(filepath)

            # Ensure 44.1kHz stereo for consistency
            audio = audio.set_frame_rate(44100).set_channels(2)
            self.sample_rate = 44100
            self.channels = 2

            # Convert to numpy array
            samples = np.array(audio.get_array_of_samples())

            # Pydub gives int16 (usually), convert to float32 [-1.0, 1.0]
            if audio.sample_width == 2:
                self.audio_data = samples.astype(np.float32) / 32768.0
            elif audio.sample_width == 4:
                self.audio_data = samples.astype(np.float32) / 2147483648.0
            else:
                # 8 bit is unsigned, specialized handling needed, but skipping for now
                self.audio_data = samples.astype(np.float32) / 128.0

            # Reshape to (frames, channels)
            # pydub stores interleaved: L, R, L, R...
            self.audio_data = self.audio_data.reshape((-1, 2))

            self.filepath = filepath
            self.position = 0

            # Reset filter states for new file
            self.update_all_filters()

            return True
        except Exception as e:
            print(f"Error loading file: {e}")
            return False

    def load_test_tone(self):
        """Generates a test sine wave (for development env without ffmpeg)."""
        self.stop()
        self.sample_rate = 44100
        self.channels = 2
        duration = 10 # seconds
        t = np.linspace(0, duration, int(self.sample_rate * duration), False)
        # Mix of frequencies to test EQ
        tone = 0.5 * np.sin(2 * np.pi * 440 * t) + \
               0.3 * np.sin(2 * np.pi * 100 * t) + \
               0.2 * np.sin(2 * np.pi * 5000 * t)

        self.audio_data = np.column_stack((tone, tone)).astype(np.float32)
        self.filepath = "Internal Test Tone"
        self.position = 0
        self.update_all_filters()

    def _design_peaking_eq(self, f0, db_gain, Q, fs):
        """
        Design a Peaking EQ filter.
        Based on Audio EQ Cookbook formulae.
        Returns: sos (Second Order Sections)
        """
        A = 10 ** (db_gain / 40.0)
        w0 = 2 * np.pi * f0 / fs
        alpha = np.sin(w0) / (2 * Q)

        b0 = 1 + alpha * A
        b1 = -2 * np.cos(w0)
        b2 = 1 - alpha * A
        a0 = 1 + alpha / A
        a1 = -2 * np.cos(w0)
        a2 = 1 - alpha / A

        # Normalize by a0
        b = np.array([b0, b1, b2]) / a0
        a = np.array([a0, a1, a2]) / a0

        return scipy.signal.tf2sos(b, a)

    def update_filter(self, index, db_gain):
        """Updates a specific band's filter."""
        self.gains[index] = db_gain
        if abs(db_gain) < 0.1:
            self.sos_filters[index] = None # Bypass if gain is near 0
            self.zi_states[index] = None
        else:
            sos = self._design_peaking_eq(
                self.bands[index], db_gain, self.q, self.sample_rate
            )
            self.sos_filters[index] = sos
            # Initialize state with zeros (n_sections, 2, channels)
            # This resets state on filter change, which might cause a minor artifact
            # but prevents instability from mismatched states.
            n_sections = sos.shape[0]
            self.zi_states[index] = np.zeros((n_sections, 2, self.channels), dtype=np.float32)

    def update_all_filters(self):
        for i in range(10):
            self.update_filter(i, self.gains[i])

    def set_preamp(self, db_gain):
        self.preamp_gain = db_gain

    def play(self):
        if self.audio_data is None:
            print("No audio loaded.")
            return

        if self.playing:
            return

        try:
            self.playing = True
            self.stream = sd.OutputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                callback=self._audio_callback,
                blocksize=self.chunk_size
            )
            self.stream.start()
        except Exception as e:
            print(f"Error starting playback: {e}")
            self.playing = False
            self.stream = None

    def pause(self):
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        self.playing = False

    def stop(self):
        self.pause()
        self.position = 0

    def _audio_callback(self, outdata, frames, time, status):
        if status:
            print(status)

        chunk_end = self.position + frames
        if chunk_end > len(self.audio_data):
            # Handle end of file / looping or padding
            # For now, just stop or pad with zeros
            remaining = len(self.audio_data) - self.position
            if remaining <= 0:
                outdata.fill(0)
                raise sd.CallbackStop # Stop playback

            data_slice = self.audio_data[self.position : len(self.audio_data)]
            # Pad the rest with zeros
            padding = np.zeros((frames - remaining, self.channels), dtype=np.float32)
            data_to_process = np.vstack((data_slice, padding))
            self.position += frames
            # (Technically we should wrap around if looping, but stop is fine)
        else:
            data_to_process = self.audio_data[self.position : chunk_end].copy()
            self.position += frames

        # Apply Pre-amp
        if self.preamp_gain != 0:
            gain_factor = 10 ** (self.preamp_gain / 20.0)
            data_to_process *= gain_factor

        # Apply EQ Filters
        # Processing per channel or both? sosfilt works on axis=-1 by default (last axis).
        # Our data is (frames, channels). We want to filter along frames (axis 0).
        for i, sos in enumerate(self.sos_filters):
            if sos is not None:
                # Ensure state exists
                if self.zi_states[i] is None:
                     n_sections = sos.shape[0]
                     self.zi_states[i] = np.zeros((n_sections, 2, self.channels), dtype=np.float32)

                # Apply filter with state persistence
                # sosfilt returns (output, final_state)
                data_to_process, self.zi_states[i] = scipy.signal.sosfilt(
                    sos, data_to_process, axis=0, zi=self.zi_states[i]
                )

        # Calculate FFT for visualization (using the processed data)
        # We take the left channel or average
        if self.channels >= 2:
            mono_view = (data_to_process[:, 0] + data_to_process[:, 1]) * 0.5
        else:
            mono_view = data_to_process[:, 0]

        # Simple FFT
        # Windowing
        window = np.hanning(len(mono_view))
        fft_res = np.fft.rfft(mono_view * window)
        mag = np.abs(fft_res)

        # Normalize and store (simplified for UI)
        # We want roughly 60 bars or so.
        # rfft size is frames/2 + 1 = 513 bins
        # Resample to 60 bins
        target_bins = 60
        # Simple averaging
        if len(mag) > target_bins:
             # Split into chunks
             indices = np.linspace(0, len(mag), target_bins + 1, dtype=int)
             new_mag = np.array([np.mean(mag[indices[i]:indices[i+1]]) for i in range(target_bins)])
             # Apply logarithmic scaling for visualization
             self.current_magnitude = np.log10(new_mag + 1e-6) * 20 # dB approx

             # Scale to 0-1 range roughly (assuming -60dB noise floor, 0dB max)
             self.current_magnitude = (self.current_magnitude + 60) / 60
             self.current_magnitude = np.clip(self.current_magnitude, 0, 1)

        # Write to output
        outdata[:] = data_to_process

    def get_spectrum(self):
        return self.current_magnitude
