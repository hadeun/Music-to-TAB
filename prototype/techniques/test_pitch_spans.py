"""Verify MIDI pitch boundaries without any recording or dataset identifiers."""
import unittest
from pitch_spans import pitch_events, build_spans


class PitchSpanTests(unittest.TestCase):
    def spans(self, notes, duration=3):
        events, end = pitch_events(notes)
        return list(build_spans(events, end, duration))

    def test_same_pitch_repeated_without_rest_stays_one_span(self):
        self.assertEqual(self.spans({0:[(60,1)],1:[(60,2)]}),[
            {"start":0,"duration":2,"pitches":[60]}])

    def test_chord_change_creates_boundary(self):
        self.assertEqual(self.spans({0:[(60,2)],1:[(64,2)]}),[
            {"start":0,"duration":1,"pitches":[60]},
            {"start":1,"duration":1,"pitches":[60,64]}])

    def test_rest_is_excluded_even_when_same_pitch_returns(self):
        self.assertEqual(self.spans({0:[(60,.5)],1:[(60,2)]}),[
            {"start":0,"duration":.5,"pitches":[60]},
            {"start":1,"duration":1,"pitches":[60]}])

    def test_invalid_boundaries_are_rejected(self):
        for events,end in [([{"time":1,"pitches":[60]}],1),
                           ([{"time":0,"pitches":[128]}],1),
                           ([{"time":0,"pitches":[60]},{"time":0,"pitches":[64]}],1)]:
            with self.assertRaises(ValueError):
                list(build_spans(events,end,3))


if __name__=='__main__':
    unittest.main()
