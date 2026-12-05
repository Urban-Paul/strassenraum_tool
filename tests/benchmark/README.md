Synthetische Testpläne mit bekannter Wahrheit (eigene Werke).
Im Ordner tests/benchmark: `python3 gen.py`, dann `python3 run.py`.
Stand Version 1.72, mittlere Kronen-IoU je Stil (Tool-Kreise gegen Wahrheit): A flach 0,73 (1.69: 0,12), B nur Umriss 0,94 (1.69: 0,00), C bunt 0,49 (0,40), D halbtransparent 0,61. Kronendeckung B 17,3 % bei Wahrheit 17,7 %.
Die Pläne sind einfacher als echte Entwürfe (keine Schatten, Texturen, Möblierung). Aussage nur: an synthetischen Testplänen.
Stand Version 1.78 (train_test.py, Farbe je Stil an Plan _0 angelernt, auf _1 bis _4 angewendet), mittlere Kronen-IoU: A flach 0,93 (Automatik 0,73), C bunt 0,93 (0,49), D halbtransparent 0,78 (0,60). B nur Umriss nicht gemessen (Kronenfarbe ist dort nur der Ring). Nur synthetische Pläne.
