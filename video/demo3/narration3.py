"""DEMO3 voice-over: one entry per spoken line. The single source for the voice and, in the voiced cut, the captions.

Text is written as the screen prints it (numbers as the console and the ledger show them); SAY gives how the
voice reads it. A line starts at a film time, or at a beat of a footage scene, (scene, beat label, n, offset s), the
same anchors as CAPTIONS in build_hf.py; the voice's first word lands on that time and the line must end at least
GAP s before the next one starts (build_hf.py checks). Every claim is one the screen shows at that moment or one
of the silent cut's captions; the sources of each number are in SHOTLIST.md (shot list, section 2, and the
narration sheet, section 5).
"""
import re

GAP = 0.15

LINES = [
    # id, anchor, goal tag, text
    ("l01", 1.55, "", "At 06:15, 37 meters go silent."),
    ("l02", 5.1, "", "Did they lose power, or only their data? Same alarm, opposite answers."),
    ("l03", 10.6, "", "SHAHID is the trust layer between meter data and action. The transformer's own meter keeps "
                      "counting: it is the witness. SHAHID weighs two causes against it, a rule table says who may "
                      "act, and every step is logged."),
    ("l04", ("s3-g1", "Next event", 0, 0.4), "G1",
     "This is the operator console, replaying a simulated day. As the day steps on, the 37 silent meters turn red."),
    ("l05", ("s3-g1", "Situation", 0, 0.4), "G1",
     "They become one item for a person, decided 30 min after the silence began."),
    ("l06", ("s3-g1", "jump 10:15", 0, 0.3), "G1",
     "At 09:45, a data concentrator fails: 20 meters, a communication failure."),
    ("l07", ("s3-g1", "Meter health", 0, 0.2), "G1",
     "A meter replaying old readings is flagged for an investigator."),
    ("l08", ("s4-g2", "row 06:15", 0, 0.2), "G2",
     "Every verdict says why, in numbers an engineer can check. If only data were lost, the transformer would "
     "see 4.42 kWh. It sees nothing."),
    ("l09", ("s4-g2", "evidence strength", 0, 1.1), "G2",
     "Evidence strength for lost data: 0.003. An outage."),
    ("l10", ("s4-g2", "alternative", 0, 2.8), "G2",
     "The alternative is named, and so is what would change the call."),
    ("l11", ("s4-g2", "Trace", 0, 0.4), "G2",
     "The dotted line is what the transformer would track if only data were lost."),
    ("l12", ("s5-g3", "row 06:15", 0, 0.1), "G3",
     "A person approves every outage: the AI never dispatches a crew or disconnects a customer."),
    ("l13", ("s5-g3", "row 12:30", 0, 1.0), "G3",
     "This one is too close to call. The system abstains, and a person decides, with a reason."),
    ("l14", ("s5-g3", "jump 10:15", 0, -0.8), "G3",
     "A communication failure stays provisional: re-checked 8 h after the silence."),
    ("l15", ("s5-g3", "Audit", 0, 0.3), "G3",
     "Approvals under 5 s are flagged, and every action is hash-chained."),
    ("l16", ("s5-g3", "one digit changed", 0, 0.8), "G3",
     "Change one digit in a copy of the log, and verification fails."),
    ("l17", ("s6-g4", "Collective", 0, 0.3), "G4",
     "Nodes share signed patterns, never readings or meter ids. Here, one bulletin carries a meter id."),
    ("l18", ("s6-g4", "Run exchange", 0, 0.3), "G4",
     "The coordinator checks each bulletin, and excludes this one."),
    ("l19", ("s6-g4", "excluded: meter id", 0, 0.7), "G4",
     "Three simulated nodes: a demonstration, not a measurement."),
    ("l20", ("s7a-fail", "Outages awaiting approval", 0, 0.3), "",
     "Where it fails: a feeder outage, called a comms failure at 0.999."),
    ("l21", ("s7a-fail", "fits neither cause", 0, 0.1), "",
     "The guard catches it. The detector does not."),
    ("l22", ("s7a-fail", "row 11:00", 0, 0.3), "",
     "Two events at once: the outage is missed. It reaches a person only as a comms item."),
    ("l23", 152.5, "",
     "Same held-out episodes: a naive rule decides more, and errs more. SHAHID hands the rest to a person."),
    ("l24", 161.1, "", "72.3% decided without a person."),
    ("l25", 165.1, "", "SHAHID, Arabic for witness. It asks the transformer."),
]

NO_CAPTION = {"l25"}  # the end card prints these words itself

# how the voice reads what the screen prints (applied in this order)
SAY = [
    ("06:15", "six fifteen"), ("09:45", "nine forty-five"), ("37 ", "thirty-seven "), ("20 meters", "twenty meters"),
    ("30 min", "thirty minutes"), ("4.42 kWh", "four point four two kilowatt-hours"),
    ("0.003", "zero point zero zero three"), ("0.999", "zero point nine nine nine"), ("8 h", "eight hours"),
    ("5 s", "five seconds"), ("72.3%", "seventy-two point three percent"), ("meter ids", "meter IDs"),
    ("meter id", "meter ID"),
    # the name in Arabic script with its vowel marks, so the voice says shāhid, "witness" (chosen by ear from four
    # takes, 10 Dec); the respelling "Shaheed" reads as shahīd, "martyr"
    ("SHAHID", "شَاهِد"),
]
CHUNK = 90  # caption characters: sentences are joined while they fit, about two lines at 36 px


def say(text):
    for a, b in SAY:
        text = text.replace(a, b)
    return text


def chunks(text):
    """The line's caption pieces, whole sentences joined while they fit CHUNK characters."""
    out = []
    for s in re.split(r"(?<=[.?!])\s+", text.strip()):
        if out and len(out[-1]) + 1 + len(s) <= CHUNK:
            out[-1] += " " + s
        else:
            out.append(s)
    return out


def spoken(text):
    """Exactly what is sent to the voice: the spoken form of each caption piece, joined by one space."""
    return " ".join(say(c) for c in chunks(text))


def chunk_offsets(text):
    """Character offset in spoken(text) where each caption piece starts."""
    offs, at = [], 0
    for c in chunks(text):
        offs.append(at)
        at += len(say(c)) + 1
    return offs


if __name__ == "__main__":
    words = 0
    for lid, anchor, tag, text in LINES:
        n = len(spoken(text).split())
        words += n
        print(f"{lid} {str(anchor):45} {n:3d} w  {spoken(text)}")
    print(f"{words} spoken words in {len(LINES)} lines")
