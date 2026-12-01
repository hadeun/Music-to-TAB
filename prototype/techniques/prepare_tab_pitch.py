"""Group MIDI pitch events into continuous analysis spans."""

import json
import math


def pitch_events(onsets):
    events = []
    active = []
    for start, notes in sorted(onsets.items()):
        if active and start - max(end for _, end in active) >= 0.12:
            events.append({"time": max(end for _, end in active), "pitches": [], "techniques": []})
        active = [(pitch, end) for pitch, end in active if end > start]
        active.extend(notes)
        events.append({"time": start, "pitches": [pitch for pitch, _ in active], "techniques": []})
    return events, max((end for _, end in active), default=0)



def labels(event, key):
    values = event.get(key)
    if values is None:
        return None
    if not isinstance(values, list) or any(
        not isinstance(value, str) or not value.strip() for value in values
    ):
        raise ValueError(f"{key} must be a list of nonempty strings")
    return set(values)


def build_examples(recording, audio_duration, transition_context):
    source = {
        "group": recording["song_id"],
        "source_recording": recording["recording_id"],
        "permission_ref": recording["permission_ref"],
    }
    if any(not isinstance(value, str) or not value.strip() for value in source.values()):
        raise ValueError("song_id, recording_id and permission_ref must be nonempty strings")
    end = recording["end"]
    if not math.isfinite(end) or not 0 < end <= audio_duration:
        raise ValueError("end must be within the audio")

    runs = []
    previous_onset = -1
    for event in recording["events"]:
        onset = event["time"]
        if not math.isfinite(onset) or not 0 <= onset < end or onset <= previous_onset:
            raise ValueError("TAB onset times must be strictly increasing and before end")
        previous_onset = onset
        pitches = event["pitches"]
        if not isinstance(pitches, list) or any(
            type(pitch) is not int or not 0 <= pitch <= 127 for pitch in pitches
        ):
            raise ValueError("pitches must be a list of MIDI pitch numbers")
        pitch_set = sorted(set(pitches))
        note_labels = labels(event, "techniques")
        transition_labels = labels(event, "transition")

        if runs and runs[-1]["pitches"] == pitch_set:
            if transition_labels:
                raise ValueError("transition labels require a change of TAB pitch")
            run = runs[-1]
            run["onsets"].append(onset)
            if run["labels"] is None or note_labels is None:
                run["labels"] = None
            else:
                run["labels"].update(note_labels)
        else:
            runs.append({
                "pitches": pitch_set, "onsets": [onset],
                "labels": note_labels, "transition": transition_labels,
            })

    def example(kind, start, stop, techniques, **details):
        return {
            **source, "kind": kind, "start": start, "duration": round(stop - start, 9),
            "labels": sorted(techniques), **details,
        }

    for index, run in enumerate(runs):
        onset = run["onsets"][0]
        stop = runs[index + 1]["onsets"][0] if index + 1 < len(runs) else end
        pitches = run["pitches"]
        if pitches and run["labels"] is not None:
            yield example("pitch_span", onset, stop, run["labels"],
                          pitches=pitches, tab_onsets=run["onsets"])

        previous = runs[index - 1] if index else None
        if previous and previous["pitches"] and pitches and run["transition"] is not None:
            yield example(
                "pitch_transition", max(previous["onsets"][0], onset - transition_context),
                min(stop, onset + transition_context), run["transition"], boundary=onset,
                from_pitches=previous["pitches"], to_pitches=pitches,
            )
        elif run["transition"]:
            raise ValueError("a labeled transition must connect two pitched TAB events")
