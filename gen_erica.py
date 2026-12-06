#!/usr/bin/env python3
"""Generate EricaSynths.cki: Erica Synths Resonant Filterbank and Bullfrog Drums.

CC numbers come from the MIDI implementation charts in the two manuals
(Resonant Filterbank manual p.20; Bullfrog Drums manual V2, May 2026, p.26).

    RFB Filtbank   Resonant Filterbank, CC only, channel 2
    BF Voice 1-7   Bullfrog Drums in MULTI channel mode: voice n on channel n,
                   notes play the voice pitched (C-4 = the voice's own pitch)

Both default to Cirklon DIN outputs so the performance runs from the
Cirklon's memory with no laptop in the chain:

    Cirklon MIDI out 2 -> Filterbank MIDI IN      (CONFIG > MIDI > MIDI IN CH = 2)
    Cirklon MIDI out 3 -> Bullfrog Drums MIDI IN  (CONFIG step 2 = DIN5, step 4 = MLT)

    python3 gen_erica.py [--filterbank-port 2] [--bullfrog-port 3]
"""
import argparse
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def cc_def(label, start=0):
    return {"label": label, "min_val": 0, "max_val": 127, "start_val": start}


def instrument(port, chan, slots, ccs, default_note="C 3", no_fts=False):
    """slots: ordered CC numbers for the TRACK page; ccs: {cc: (label, start)} incl. extras for aux lanes."""
    inst = {
        "midi_port": port,
        "midi_chan": chan,
        "default_note": default_note,
        "default_patt": "P3",
        "poly_spread": "off",
    }
    if no_fts:
        inst["no_fts"] = True
    track_values = {}
    for n, cc in enumerate(slots, start=1):
        track_values[f"slot_{n}"] = {"MIDI_CC": cc, "label": ccs[cc][0]}
    for ctrl in ["pgm", "xpos", "leng%", "velo%"]:
        n += 1
        track_values[f"slot_{n}"] = {"track_control": ctrl}
    inst["track_values"] = track_values
    inst["CC_defs"] = {f"CC_{cc}": cc_def(label, start) for cc, (label, start) in sorted(ccs.items())}
    return inst


def filterbank(port):
    # Filterbank mode: CC 70-79 = band 1-10 gain (the same CCs drive other
    # parameters in Filter / Clocked / Dynamic EQ modes, see manual p.20).
    ccs = {69 + b: (f"Band{b}", 64) for b in range(1, 11)}
    ccs.update({
        80: ("Low", 64), 81: ("Mid", 64), 82: ("High", 64), 83: ("AllBnd", 64),
        84: ("Reso", 0),
        96: ("Mix", 127), 97: ("Spread", 64),
    })
    ccs.update({84 + n: (f"FB{n}", 0) for n in range(1, 11)})   # 85-94 feedback ch 1-10
    ccs[95] = ("FBAll", 0)
    slots = [84, 96, 97, 80, 81, 82, 83, 95]
    return instrument(port, 2, slots, ccs, no_fts=True)


def bullfrog_voice(port, voice):
    ccs = {
        70: ("Pitch", 64), 71: ("Decay", 64), 72: ("LoopPt", 0), 73: ("Cutoff", 127),
        74: ("Reso", 0), 75: ("Drive", 0), 76: ("Pan", 64), 77: ("Start", 0),
        78: ("End", 127), 79: ("Level", 100),
        80: ("Revers", 127),   # 0-63 on, 64-127 off
        82: ("Loop", 127),     # 0-63 on, 64-127 off
    }
    slots = [70, 71, 73, 74, 75, 76, 79, 72]
    return instrument(port, voice, slots, ccs, default_note="C 4")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--filterbank-port", default="2", help="Cirklon DIN port 1-5, or usb1-usb6")
    ap.add_argument("--bullfrog-port", default="3", help="Cirklon DIN port 1-5, or usb1-usb6")
    ap.add_argument("-o", "--out", default=os.path.join(HERE, "EricaSynths.cki"))
    args = ap.parse_args()
    port = lambda p: int(p) if p.isdigit() else p
    data = {"RFB Filtbank": filterbank(port(args.filterbank_port))}
    for v in range(1, 8):
        data[f"BF Voice {v}"] = bullfrog_voice(port(args.bullfrog_port), v)
    with open(args.out, "w") as f:
        json.dump({"instrument_data": data}, f, indent="\t")
        f.write("\n")
    print(f"wrote {args.out}: {len(data)} instruments")


if __name__ == "__main__":
    main()
