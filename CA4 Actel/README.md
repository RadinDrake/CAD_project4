# CA4 – Vocal FX filter built only from Actel modules

Structural implementation of the biquad/saturator filter of `CA4.pdf` using
nothing but `c1`, `c2` and `register` (plus the two ROMs).

* critical path: 6 Actel modules = 240 ps (< 250 ps, 4 GHz)
* a sample is accepted every 8 cycles, `y_valid` rises 6 cycles after acceptance
* bit-exact with `vocal_fx.py` for the `classic`, `harsh` and `fuzz` presets

```
./run.sh song.mp3 fuzz 1        # prepare -> simulate -> compare -> rebuild wav
python3 tools/run_tests.py      # regression (21 stimuli, timing-accurate simulation)
python3 tools/sta.py            # static timing analysis + netlist audit (needs yosys)
python3 tools/gen_mac_tree.py -o mac_tree.v
tools/make_zip.sh SID1 SID2     # CAD_CA4_<SID1>_<SID2>.zip
```

Full report (Persian): `docs/report.pdf` (source `docs/report.md`).
`../CA4 RTL` holds the original behavioural RTL (also passes the same tests).
