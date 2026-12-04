"""Group inferred MIDI pitches into contiguous audio analysis spans."""
import math


def pitch_events(onsets):
    events = []
    active = []
    for start, notes in sorted(onsets.items()):
        if active and start - max(end for _, end in active) >= 0.12:
            events.append({"time": max(end for _, end in active), "pitches": []})
        active = [(pitch, end) for pitch, end in active if end > start]
        active.extend(notes)
        events.append({"time": start, "pitches": [pitch for pitch, _ in active]})
    return events, max((end for _, end in active), default=0)


def build_spans(events, end, audio_duration):
    if not math.isfinite(end) or not 0 < end <= audio_duration:
        raise ValueError("end must be within the audio")
    runs = []
    previous = -1
    for event in events:
        onset, pitches = event["time"], event["pitches"]
        if not math.isfinite(onset) or not 0 <= onset < end or onset <= previous:
            raise ValueError("Pitch event times must be strictly increasing and before end")
        if not isinstance(pitches, list) or any(type(pitch) is not int or not 0 <= pitch <= 127 for pitch in pitches):
            raise ValueError("pitches must be a list of MIDI pitch numbers")
        previous = onset
        pitches = sorted(set(pitches))
        if not runs or runs[-1]["pitches"] != pitches:
            runs.append({"start": onset, "pitches": pitches})
    for index, run in enumerate(runs):
        stop = runs[index + 1]["start"] if index + 1 < len(runs) else end
        if run["pitches"]:
            yield {"start": run["start"], "duration": round(stop - run["start"], 9), "pitches": run["pitches"]}
