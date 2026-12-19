"""German catalog for server-written text (recommendations, warnings, PDF). Keys are the English templates."""

DE = {
    # Coach
    "Position summary for {p}.": "Positionsübersicht für {p}.",
    "Golden rule: change one thing at a time, in small steps, ride for a few days, then re-test. Comfort and pain-free riding always beat textbook numbers.":
        "Goldene Regel: Ändere immer nur eine Sache, in kleinen Schritten, fahre ein paar Tage damit und miss dann neu. "
        "Komfort und schmerzfreies Fahren gehen immer vor Lehrbuchwerten.",
    "All measured angles are within the typical range for this riding style. If you're comfortable and pain-free, leave it alone. Great fit!":
        "Alle gemessenen Winkel liegen im typischen Bereich für diesen Fahrstil. Wenn du bequem und schmerzfrei fährst, "
        "lass es so. Sehr gute Position!",
    "Here is what to work on, in order of importance:": "Daran solltest du arbeiten, nach Wichtigkeit geordnet:",

    # Warnings
    "Cadence was {c:.0f} rpm. Film at a steady {lo}–{hi} rpm: very low or very high cadence changes hip rocking and upper-body movement, so those readings are less comparable.":
        "Die Trittfrequenz lag bei {c:.0f} U/min. Filme bei gleichmäßigen {lo}–{hi} U/min: Sehr niedrige oder sehr hohe "
        "Trittfrequenz verändert Beckenkippen und Oberkörperbewegung, diese Werte sind dann schlechter vergleichbar.",
    "The rider was found in only {p:.0%} of frames. Brighter, even light and a plain background will make results steadier.":
        "Der Fahrer wurde nur in {p:.0%} der Bilder erkannt. Helleres, gleichmäßiges Licht und ein ruhiger Hintergrund "
        "machen die Ergebnisse stabiler.",
    "Tracking is noisy (knee scatter ±{sd:.0f}° around the model). Results are approximate: film side-on, steady, in good light, with the rider seated and pedalling.":
        "Das Tracking ist unruhig (Kniestreuung ±{sd:.0f}° um das Modell). Die Ergebnisse sind Näherungen: Filme genau von "
        "der Seite, ruhig, bei gutem Licht, sitzend und tretend.",
    "Both legs were found in only {p:.0%} of frames. Better light and a plain background will help.":
        "Beide Beine wurden nur in {p:.0%} der Bilder erkannt. Besseres Licht und ein ruhiger Hintergrund helfen.",
    "Front/rear analysis is a beta. The hints come from published ranges and haven't been checked against real clips yet. Treat them as a prompt to look closer, not as a verdict.":
        "Die Analyse von vorne/hinten ist eine Beta. Die Hinweise beruhen auf publizierten Bereichen und wurden noch nicht an "
        "echten Clips geprüft. Verstehe sie als Anlass, genauer hinzusehen, nicht als Urteil.",
    "A photo represents a static snapshot. For dynamic pedalling biomechanics, upload a 10–30s video.":
        "Ein Foto ist eine statische Momentaufnahme. Für die Biomechanik beim Treten lade ein Video von 10–30 s hoch.",
    "The clip is shorter than 8 s. Record 20–30 s of steady pedalling for tighter results.":
        "Der Clip ist kürzer als 8 s. Nimm 20–30 s gleichmäßiges Treten auf, dann werden die Ergebnisse genauer.",
    "The clip is shorter than 8 s. Record 20–30 s of steady pedalling.":
        "Der Clip ist kürzer als 8 s. Nimm 20–30 s gleichmäßiges Treten auf.",
    "The knee barely changed angle. Pedal continuously while recording.":
        "Der Kniewinkel hat sich kaum verändert. Tritt während der Aufnahme durchgehend.",
    "The camera doesn't look fully side-on (both shoulders are visible). Place it square to the bike, at 90°.":
        "Die Kamera steht nicht ganz seitlich (beide Schultern sind sichtbar). Stelle sie im rechten Winkel zum Rad auf.",
    "The pedal stroke couldn't be modelled, so angles use whole-clip percentiles. Make sure the near foot and pedal are visible through the full stroke.":
        "Der Tretzyklus ließ sich nicht modellieren, die Winkel stammen deshalb aus Perzentilen des ganzen Clips. Achte darauf, "
        "dass der kameranahe Fuß und das Pedal über die ganze Umdrehung sichtbar sind.",
    "No millimetre scale: the crank circle wasn't clear and no rider height was given, so adjustments are shown in degrees only.":
        "Kein Millimetermaßstab: Der Kurbelkreis war nicht klar erkennbar und es wurde keine Körpergröße angegeben, daher "
        "stehen Anpassungen nur in Grad da.",
    "The Ultralytics engine has no heel or toe points, so the foot is estimated from the shank. Ankle and foot-angle readings are approximate; knee, hip and saddle height are unaffected.":
        "Die Ultralytics-Engine liefert keine Ferse und Zehe, der Fuß wird daher aus dem Unterschenkel geschätzt. Sprunggelenk- "
        "und Fußwinkel sind Näherungen; Knie, Hüfte und Sattelhöhe sind nicht betroffen.",
    "Back roundness needs the MediaPipe engine (it reads the rider's silhouette). Re-run with MediaPipe to see the back and posture analysis.":
        "Die Rückenrundung braucht die MediaPipe-Engine (sie liest die Silhouette). Analysiere erneut mit MediaPipe, um Rücken "
        "und Haltung zu sehen.",
    "Pedals aren't at 6 o'clock (BDC) or 12 o'clock (TDC). For saddle height measurement, take a photo with the pedal nearest the camera at 6 o'clock.":
        "Die Pedale stehen weder auf 6 Uhr (UT) noch auf 12 Uhr (OT). Für die Sattelhöhe fotografiere mit dem kameranahen "
        "Pedal auf 6 Uhr.",
    "Pedal is at TDC (12 o'clock). For complete saddle height verification, capture at 6 o'clock.":
        "Das Pedal steht im oberen Totpunkt (12 Uhr). Für die Prüfung der Sattelhöhe fotografiere auf 6 Uhr.",
    "Couldn't see the leg clearly (hip / knee / ankle).": "Das Bein war nicht klar erkennbar (Hüfte / Knie / Sprunggelenk).",

    # Range notes
    "Limited flexibility: hip and torso targets opened by 5°.": "Eingeschränkte Beweglichkeit: Zielwerte für Hüfte und Oberkörper um 5° geöffnet.",
    "Good flexibility: hip and torso targets lowered by 3°.": "Gute Beweglichkeit: Zielwerte für Hüfte und Oberkörper um 3° abgesenkt.",
    "Front-of-knee pain: favour a slightly higher saddle (less knee bend).": "Schmerzen vorne am Knie: eher etwas höherer Sattel (weniger Kniebeugung).",
    "Back-of-knee pain: avoid over-extension at the bottom of the stroke.": "Schmerzen in der Kniekehle: Überstreckung unten im Tretzyklus vermeiden.",
    "Lower-back pain: hip and torso targets opened by 3°.": "Schmerzen im unteren Rücken: Zielwerte für Hüfte und Oberkörper um 3° geöffnet.",
    "Neck, shoulder or hand pain: shorter reach and a slightly higher front end.": "Nacken-, Schulter- oder Handbeschwerden: kürzerer Reach und etwas höhere Front.",
    "These targets are estimates: no published dynamic ranges exist for this riding style.": "Diese Zielwerte sind Schätzungen: Für diesen Fahrstil gibt es keine publizierten dynamischen Bereiche.",

    # Recommendations
    "Raise your saddle ~{mm:.0f} mm": "Sattel ca. {mm:.0f} mm höher",
    "Your knee only opens to {ke:.0f}° at the bottom (target {lo}–{hi}°). A low saddle overloads the front of the knee and wastes power. Raise it in 3–5 mm steps and re-test.":
        "Dein Knie öffnet unten nur bis {ke:.0f}° (Ziel {lo}–{hi}°). Ein zu tiefer Sattel überlastet das vordere Knie und "
        "kostet Kraft. Erhöhe ihn in Schritten von 3–5 mm und miss neu.",
    "Lower your saddle ~{mm:.0f} mm": "Sattel ca. {mm:.0f} mm tiefer",
    "Your knee opens to {ke:.0f}° at the bottom (target {lo}–{hi}°). Over-extension often causes hip rocking and pain behind the knee. Lower it in 3–5 mm steps and re-test.":
        "Dein Knie öffnet unten bis {ke:.0f}° (Ziel {lo}–{hi}°). Überstreckung führt oft zu Beckenkippen und Schmerzen in der "
        "Kniekehle. Senke ihn in Schritten von 3–5 mm und miss neu.",
    "Toes point down hard at the bottom: saddle may be high": "Fußspitze unten stark nach unten: Sattel evtl. zu hoch",
    "Your foot is {pf:.0f}° toe-down at the bottom of the stroke (typical 5–15°). Pointing the toes reaches for a pedal that is too far away, so the knee angle ({ke:.0f}°) can look fine while the saddle is too high. Lower the saddle 3–5 mm and re-test: if the toes level out and the knee stays in range, keep it.":
        "Dein Fuß ist unten im Tretzyklus {pf:.0f}° nach unten gestreckt (typisch 5–15°). Mit der Fußspitze greifst du nach "
        "einem Pedal, das zu weit weg ist – der Kniewinkel ({ke:.0f}°) kann dann gut aussehen, obwohl der Sattel zu hoch ist. "
        "Senke den Sattel um 3–5 mm und miss neu: Wird der Fuß flacher und bleibt das Knie im Bereich, behalte es bei.",
    "Your heel drops at the bottom of the stroke": "Deine Ferse sinkt unten im Tretzyklus ab",
    "Your foot is {pfa:.0f}° heel-down at the bottom. A dropped heel straightens the knee, so part of the over-extension ({ke:.0f}°) is pedalling style rather than saddle height. Lower the saddle in small steps and re-check the ankle with each step.":
        "Dein Fuß steht unten {pfa:.0f}° fersenabwärts. Eine abgesenkte Ferse streckt das Knie, ein Teil der Überstreckung "
        "({ke:.0f}°) ist also Tretstil und nicht Sattelhöhe. Senke den Sattel in kleinen Schritten und prüfe das "
        "Sprunggelenk jedes Mal mit.",
    "Knee is cramped at the top of the stroke": "Knie ist oben im Tretzyklus stark gebeugt",
    "Knee closes to {kf:.0f}° (target {lo}–{hi}°). The stroke model predicts {crank:g} mm cranks would open it, with the saddle raised by the difference. Sliding the saddle back a few mm also helps.":
        "Das Knie schließt sich bis {kf:.0f}° (Ziel {lo}–{hi}°). Laut Tretmodell öffnen es {crank:g}-mm-Kurbeln, wenn der "
        "Sattel um die Differenz höher kommt. Den Sattel ein paar mm nach hinten zu schieben hilft ebenfalls.",
    "Knee closes to {kf:.0f}° (target {lo}–{hi}°). Consider sliding the saddle back a few mm or trying shorter cranks (e.g. 165–170 mm).":
        "Das Knie schließt sich bis {kf:.0f}° (Ziel {lo}–{hi}°). Schiebe den Sattel ein paar mm zurück oder probiere kürzere "
        "Kurbeln (z. B. 165–170 mm).",
    "Open up your hip angle": "Hüftwinkel öffnen",
    "Your hip closes to {hc:.0f}° (target {lo}–{hi}°). Raise the bars (spacers / stem flip) or try {crank:g} mm cranks: the stroke model predicts about {gain:.0f}° more hip angle with them (raise the saddle {dh:.0f} mm at the same time).":
        "Deine Hüfte schließt sich bis {hc:.0f}° (Ziel {lo}–{hi}°). Lenker höher (Spacer / Vorbau drehen) oder "
        "{crank:g}-mm-Kurbeln: Laut Tretmodell bringen sie etwa {gain:.0f}° mehr Hüftwinkel (Sattel gleichzeitig "
        "{dh:.0f} mm höher).",
    "Your hip closes to {hc:.0f}° (target {lo}–{hi}°). Try raising the bars (spacers / stem flip), shorter cranks, or (on a tri bike) moving the saddle slightly forward.":
        "Deine Hüfte schließt sich bis {hc:.0f}° (Ziel {lo}–{hi}°). Probiere einen höheren Lenker (Spacer / Vorbau drehen), "
        "kürzere Kurbeln oder (am Triathlonrad) den Sattel etwas nach vorne.",
    "You have room to get lower": "Du hast Spielraum für eine tiefere Position",
    "Hip angle of {hc:.0f}° is more open than needed for this style (target {lo}–{hi}°). If you want more speed, drop the bars gradually.":
        "Ein Hüftwinkel von {hc:.0f}° ist offener als für diesen Stil nötig (Ziel {lo}–{hi}°). Wenn du schneller werden "
        "willst, senke den Lenker schrittweise.",
    "Position is more upright than typical for this style": "Position ist aufrechter als für diesen Stil üblich",
    "Torso at {to:.0f}° (typical {lo}–{hi}°). Fine if comfort is the goal; otherwise lower the bars 5–10 mm at a time. Rough estimate: 5° lower saves about {w:.0f} W at {v:.0f} km/h.":
        "Oberkörper bei {to:.0f}° (typisch {lo}–{hi}°). In Ordnung, wenn Komfort das Ziel ist; sonst den Lenker in Schritten "
        "von 5–10 mm senken. Grobe Schätzung: 5° tiefer spart etwa {w:.0f} W bei {v:.0f} km/h.",
    "Torso at {to:.0f}° (typical {lo}–{hi}°). Fine if comfort is the goal; otherwise lower the bars 5–10 mm at a time.":
        "Oberkörper bei {to:.0f}° (typisch {lo}–{hi}°). In Ordnung, wenn Komfort das Ziel ist; sonst den Lenker in Schritten "
        "von 5–10 mm senken.",
    "Position is very low: check it's sustainable": "Position ist sehr tief: Prüfe, ob du sie halten kannst",
    "Torso at {to:.0f}° (typical {lo}–{hi}°). If you feel neck/back strain or can't hold it for long, raise the bars slightly.":
        "Oberkörper bei {to:.0f}° (typisch {lo}–{hi}°). Wenn Nacken oder Rücken belastet sind oder du sie nicht lange hältst, "
        "Lenker etwas höher.",
    "Reach looks short": "Reach wirkt kurz",
    "Shoulder angle {sh:.0f}° (target {lo}–{hi}°). You may feel cramped. A 10 mm longer stem (or extending aerobar pads forward) is a common fix.":
        "Schulterwinkel {sh:.0f}° (Ziel {lo}–{hi}°). Du sitzt vermutlich gedrungen. Üblich ist ein 10 mm längerer Vorbau "
        "(oder die Aufliegerpads weiter nach vorne).",
    "Reach looks long": "Reach wirkt lang",
    "Shoulder angle {sh:.0f}° (target {lo}–{hi}°). Stretching for the bars loads the neck and shoulders. Try a 10 mm shorter stem or move pads back.":
        "Schulterwinkel {sh:.0f}° (Ziel {lo}–{hi}°). Das Strecken zum Lenker belastet Nacken und Schultern. Probiere einen "
        "10 mm kürzeren Vorbau oder setze die Pads zurück.",
    "Soften your elbows": "Ellbogen lockerer",
    "Elbows are nearly locked ({el:.0f}°). Keep a slight bend to absorb bumps; if you can't, reach is probably too long.":
        "Die Ellbogen sind fast durchgestreckt ({el:.0f}°). Halte sie leicht gebeugt, um Stöße abzufangen; geht das nicht, "
        "ist der Reach vermutlich zu lang.",
    "Hips rock on the saddle": "Becken kippt auf dem Sattel",
    "Your hips move about {rock:.0f} mm up and down each stroke. More than ~15 mm usually means the saddle is a touch high or the cleats are too far forward.":
        "Dein Becken bewegt sich pro Umdrehung etwa {rock:.0f} mm auf und ab. Mehr als ~15 mm heißt meist: Sattel etwas zu "
        "hoch oder Cleats zu weit vorne.",
    "You slide forward and back on the saddle": "Du rutschst auf dem Sattel vor und zurück",
    "Your hips shift about {sway:.0f} mm fore-aft each stroke. Riders usually creep forward when the reach is long or the saddle nose tilts down, and back when the saddle is low. Check saddle tilt (start level) and reach. This flag is a heuristic, not a published limit.":
        "Dein Becken verschiebt sich pro Umdrehung etwa {sway:.0f} mm nach vorne und hinten. Nach vorne rutscht man meist bei "
        "langem Reach oder nach unten geneigter Sattelspitze, nach hinten bei zu tiefem Sattel. Prüfe Sattelneigung (waagrecht "
        "beginnen) und Reach. Diese Schwelle ist eine Faustregel, kein publizierter Grenzwert.",
    "The bike may be too long for you": "Das Rad ist dir möglicherweise zu lang",
    "Shoulder and elbow angles both point the same way. Adjust the stem first, and if that isn't enough consider a shorter stem, or a smaller frame if the stem is already short.":
        "Schulter- und Ellbogenwinkel weisen in dieselbe Richtung. Passe zuerst den Vorbau an; reicht das nicht, nimm einen "
        "kürzeren Vorbau oder, wenn er schon kurz ist, einen kleineren Rahmen.",
    "The bike may be too short for you": "Das Rad ist dir möglicherweise zu kurz",
    "Shoulder and hip angles both point the same way. Adjust the stem first, and if that isn't enough consider a longer stem, or a larger frame if the stem is already long.":
        "Schulter- und Hüftwinkel weisen in dieselbe Richtung. Passe zuerst den Vorbau an; reicht das nicht, nimm einen "
        "längeren Vorbau oder, wenn er schon lang ist, einen größeren Rahmen.",
    "Knee is {k:.0f} mm ahead of the pedal axle at 3 o'clock": "Knie {k:.0f} mm vor der Pedalachse bei 3 Uhr",
    "Knee is {k:.0f} mm behind the pedal axle at 3 o'clock": "Knie {k:.0f} mm hinter der Pedalachse bei 3 Uhr",
    "A knee roughly above the pedal axle is a common starting point, but riders differ. If you have knee pain, try moving the saddle back a few mm and re-test. Saddle height comes first.":
        "Ein Knie etwa über der Pedalachse ist ein üblicher Ausgangspunkt, aber Fahrer sind verschieden. Bei Knieschmerzen "
        "schiebe den Sattel ein paar mm zurück und miss neu. Die Sattelhöhe kommt zuerst.",
    "A knee roughly above the pedal axle is a common starting point, but riders differ. If you have knee pain, try moving the saddle forward a few mm and re-test. Saddle height comes first.":
        "Ein Knie etwa über der Pedalachse ist ein üblicher Ausgangspunkt, aber Fahrer sind verschieden. Bei Knieschmerzen "
        "schiebe den Sattel ein paar mm nach vorne und miss neu. Die Sattelhöhe kommt zuerst.",
    "Check saddle tilt and width": "Sattelneigung und -breite prüfen",
    "Saddle discomfort is often tilt (start level, then 1–2° nose down) or a saddle too narrow for your sit bones, rather than height.":
        "Sattelbeschwerden kommen oft von der Neigung (waagrecht beginnen, dann 1–2° Spitze nach unten) oder einem Sattel, der "
        "für deine Sitzknochen zu schmal ist, seltener von der Höhe.",
    "Check cleat position": "Cleat-Position prüfen",
    "Knee pain that persists with a good saddle height often comes from cleat rotation or fore-aft position. Ball of the foot over the pedal spindle is the start point.":
        "Knieschmerzen trotz guter Sattelhöhe kommen oft von Rotation oder Längsposition der Cleats. Ausgangspunkt: Großzehenballen "
        "über der Pedalachse.",
    "Upper body is moving a lot": "Oberkörper bewegt sich stark",
    "Your torso angle varies by {tr:.0f}° while pedalling. Rocking usually means the saddle is too high, or you're filming during a very hard effort.":
        "Dein Oberkörperwinkel schwankt beim Treten um {tr:.0f}°. Schaukeln heißt meist: Sattel zu hoch, oder die Aufnahme "
        "entstand bei sehr hoher Belastung.",

    # Posture
    "{title} (beta)": "{title} (Beta)",
    " (about {mm:.0f} mm of curve)": " (etwa {mm:.0f} mm Wölbung)",
    "Keep the chest open to avoid rounding": "Brust offen halten, damit der Rücken nicht rund wird",
    "Your upper back curves slightly ({r:.1f}%){bulge}. Cue a long spine and relaxed shoulders; if it worsens late in rides, check reach.":
        "Dein oberer Rücken rundet sich leicht ({r:.1f} %){bulge}. Denk an eine lange Wirbelsäule und lockere Schultern; wird "
        "es gegen Ende langer Fahrten schlimmer, prüfe den Reach.",
    "Flatten your back: shorten the reach or raise the bars": "Rücken flacher: Reach kürzen oder Lenker höher",
    "Your back rounds by {r:.1f}% of its length{bulge}. Try a stem 10 mm shorter or one 5 mm spacer under it, then roll the pelvis forward and hinge from the hips.":
        "Dein Rücken rundet sich um {r:.1f} % seiner Länge{bulge}. Probiere einen 10 mm kürzeren Vorbau oder einen 5-mm-Spacer "
        "darunter, kipp dann das Becken nach vorne und beuge dich aus der Hüfte.",
    "Flatten your back: give yourself more room": "Rücken flacher: Mach dir mehr Platz",
    "Your back rounds by {r:.1f}% of its length{bulge} while the reach is short, so you're folding to fit. Try a stem 10 mm longer, then roll the pelvis forward and hinge from the hips.":
        "Dein Rücken rundet sich um {r:.1f} % seiner Länge{bulge}, obwohl der Reach kurz ist – du faltest dich zusammen. "
        "Probiere einen 10 mm längeren Vorbau, kipp dann das Becken nach vorne und beuge dich aus der Hüfte.",
    "Back shape": "Rückenform",
    "{v:.1f}% curve": "{v:.1f} % Wölbung",
    "Pelvis stability": "Beckenstabilität",
    "Hip bounce per stroke; more than 10 mm suggests the saddle is too high.": "Beckenhub pro Umdrehung; mehr als 10 mm spricht für einen zu hohen Sattel.",
    "{tip}; target {lo:g}–{hi:g}°.": "{tip}; Ziel {lo:g}–{hi:g}°.",
    "Torso angle": "Oberkörperwinkel",
    "Shoulder angle": "Schulterwinkel",
    "Elbow bend": "Ellbogenbeugung",
    "Trunk lean versus horizontal": "Rumpfneigung gegen die Horizontale",
    "Reach from hip to elbow": "Reichweite von der Hüfte zum Ellbogen",
    "Soft elbows absorb road buzz": "Lockere Ellbogen fangen Vibrationen ab",
    "Your spine stays long and flat from hips to shoulders.": "Deine Wirbelsäule bleibt von der Hüfte bis zu den Schultern lang und flach.",
    "Your upper back curves a little. Hinge from the hips and keep the chest open.": "Dein oberer Rücken rundet sich etwas. Beuge dich aus der Hüfte und halte die Brust offen.",
    "Your back hunches over the bars. Usually a sign the reach is too long or the bars too low.": "Du machst über dem Lenker einen Buckel. Meist ein Zeichen für zu langen Reach oder zu tiefen Lenker.",
    "Neutral back": "Neutraler Rücken",
    "Slight rounding": "Leichte Rundung",
    "Rounded back": "Runder Rücken",
    # Back & posture panel (drawn with OpenCV, so umlauts are transliterated at draw time)
    "TDC": "OT",
    "BDC": "UT",
    "3 o'clock": "3 Uhr",
    "9 o'clock": "9 Uhr",
    "Back shape": "Rückenform",
    "Back curve around the crank": "Rückenkrümmung um die Kurbel",
    "Dots: single frames. Line: mean per 15 deg of crank.": "Punkte: Einzelbilder. Linie: Mittel je 15 Grad Kurbel.",
    "Average back shape (band: most arched to most rounded stroke)": "Mittlere Rückenform (Band: flachster bis rundester Tritt)",
    "Shoulders": "Schultern",
    "Hips": "Hüfte",
    "< arched": "< hohl",
    "rounded >": "rund >",
    "Back curve: {r:.1f}% of back length ({mm:.0f} mm)": "Rückenkrümmung: {r:.1f} % der Rückenlänge ({mm:.0f} mm)",
    "Back curve: {r:.1f}% of back length": "Rückenkrümmung: {r:.1f} % der Rückenlänge",
    "Rounded in {p:.0f}% of frames": "Rund in {p:.0f} % der Bilder",
    "Avg stroke time: {s:.2f}s": "Mittlere Umdrehungszeit: {s:.2f} s",
    "Fastest: Stroke {n} - {s:.2f}s": "Schnellste: Umdrehung {n} - {s:.2f} s",
    "Slowest: Stroke {n} - {s:.2f}s": "Langsamste: Umdrehung {n} - {s:.2f} s",
    "Most rounded: stroke {n}": "Rundeste: Umdrehung {n}",
    # Share card
    "Fit score": "Fit-Score",
    "Knee angle around the crank": "Kniewinkel im Tritt",
    # Angle guide and ankle tips
    "The angle at the knee between thigh and shank when the pedal is at its lowest point (6 o'clock). 180° would be a fully straight leg.":
        "Der Winkel im Knie zwischen Oberschenkel und Unterschenkel, wenn das Pedal am tiefsten steht (6 Uhr). 180° wäre ein ganz gestrecktes Bein.",
    "The leg stays too bent: the saddle is probably too low. That loads the front of the knee and wastes power.":
        "Das Bein bleibt zu stark gebeugt: Der Sattel ist wahrscheinlich zu tief. Das belastet die Knievorderseite und kostet Kraft.",
    "The leg gets almost straight: the saddle is probably too high. The hips rock, and the back of the knee or the calf can suffer.":
        "Das Bein wird fast gestreckt: Der Sattel ist wahrscheinlich zu hoch. Das Becken wippt, und Kniekehle oder Wade können leiden.",
    "Saddle height. About 2.5 mm of height per degree, in steps of 3–5 mm.":
        "Sattelhöhe. Etwa 2,5 mm Höhe je Grad, in Schritten von 3–5 mm.",
    "The knee angle at the top of the stroke (12 o'clock), where the knee is most bent.":
        "Der Kniewinkel oben im Tritt (12 Uhr), wo das Knie am stärksten gebeugt ist.",
    "The knee folds very far: cranks too long, or the saddle too low or too far forward. Knee and hip feel pinched at the top.":
        "Das Knie klappt sehr weit zusammen: Kurbeln zu lang, oder der Sattel zu tief oder zu weit vorn. Knie und Hüfte fühlen sich oben eingeklemmt an.",
    "The knee stays open at the top. That is rarely a problem; read it together with the knee extension.":
        "Das Knie bleibt oben offen. Das ist selten ein Problem; lies es zusammen mit der Kniestreckung.",
    "Crank length, saddle setback, saddle height.": "Kurbellänge, Sattelrückversatz, Sattelhöhe.",
    "The angle at the hip between torso and thigh when the knee is at its highest point.":
        "Der Winkel in der Hüfte zwischen Oberkörper und Oberschenkel, wenn das Knie am höchsten steht.",
    "The hip folds too far. That restricts breathing and power and can pinch the hip.":
        "Die Hüfte klappt zu weit zu. Das behindert Atmung und Kraft und kann die Hüfte einklemmen.",
    "The hip stays very open: an upright position. Comfortable, but not aerodynamic.":
        "Die Hüfte bleibt sehr offen: eine aufrechte Haltung. Bequem, aber nicht aerodynamisch.",
    "Bar height, stem length, crank length (shorter cranks open the hip).":
        "Lenkerhöhe, Vorbaulänge, Kurbellänge (kürzere Kurbeln öffnen die Hüfte).",
    "The angle of the line from hip to shoulder against the horizontal. 0° is flat, 90° is upright.":
        "Der Winkel der Linie von Hüfte zu Schulter gegen die Waagerechte. 0° ist flach, 90° aufrecht.",
    "Very low: aerodynamic, but it strains neck, lower back and breathing.":
        "Sehr tief: aerodynamisch, belastet aber Nacken, unteren Rücken und Atmung.",
    "Upright: comfortable, but more air drag.": "Aufrecht: bequem, aber mehr Luftwiderstand.",
    "Bar height (spacers, stem angle) and reach.": "Lenkerhöhe (Spacer, Vorbauwinkel) und Reach.",
    "The angle at the shoulder between the upper arm and the torso.":
        "Der Winkel in der Schulter zwischen Oberarm und Oberkörper.",
    "The arms stay close to the torso: the reach is short and the bars are close.":
        "Die Arme bleiben nah am Oberkörper: Der Reach ist kurz, der Lenker nah.",
    "The arms stretch far in front of the torso: the reach is long or the bars are low. That loads shoulders, neck and hands.":
        "Die Arme strecken sich weit vor den Oberkörper: Der Reach ist lang oder der Lenker tief. Das belastet Schultern, Nacken und Hände.",
    "Stem length and bar height.": "Vorbaulänge und Lenkerhöhe.",
    "The angle at the elbow while holding the bars.": "Der Winkel im Ellbogen beim Greifen des Lenkers.",
    "Strongly bent elbows: the bars are close or low, and the arms carry weight in a cramped position.":
        "Stark gebeugte Ellbogen: Der Lenker ist nah oder tief, und die Arme tragen Gewicht in einer engen Haltung.",
    "Almost straight, locked arms: the reach is probably too long. Shocks from the road go straight into shoulders and neck.":
        "Fast gestreckte, durchgedrückte Arme: Der Reach ist wahrscheinlich zu lang. Stöße von der Straße gehen direkt in Schultern und Nacken.",
    "Stem length; keep the arms relaxed.": "Vorbaulänge; die Arme locker lassen.",
    "How far the foot points down against the shank, measured at the bottom of the stroke. 0° means the foot is at a right angle to the shank, plus means toes down.":
        "Wie weit der Fuß gegen den Unterschenkel nach unten zeigt, gemessen unten im Tritt. 0° heißt: Fuß im rechten Winkel zum Unterschenkel, plus heißt: Zehen unten.",
    "The heel drops below the pedal. That straightens the knee on paper, so part of an over-extension can be pedalling style rather than saddle height.":
        "Die Ferse sinkt unter das Pedal. Das streckt das Knie rechnerisch, ein Teil einer Überstreckung kann also Tretstil statt Sattelhöhe sein.",
    "The toes point down hard. The foot reaches for a pedal that is too far away, and a saddle that is too high can hide behind a knee angle that looks fine.":
        "Die Zehen zeigen stark nach unten. Der Fuß streckt sich nach einem zu weit entfernten Pedal, und ein zu hoher Sattel kann hinter einem unauffälligen Kniewinkel stecken.",
    "Saddle height in steps of 3–5 mm, then check the foot again. Cleat position can also change it.":
        "Sattelhöhe in Schritten von 3–5 mm, danach den Fuß erneut prüfen. Auch die Cleat-Position kann ihn verändern.",
    "Your foot points down a little more than typical": "Dein Fuß zeigt etwas stärker nach unten als üblich",
    "Your foot is {pf:.0f}° toe-down at the bottom of the stroke (typical 5–15°). On its own that is fine. If your calves tire early or the Achilles tendon complains, lower the saddle 3 mm and check whether the foot levels out while the knee stays in range.":
        "Dein Fuß steht unten im Tritt {pf:.0f}° nach unten (üblich 5–15°). Für sich genommen ist das in Ordnung. Wenn deine Waden früh ermüden oder die Achillessehne zwickt, senke den Sattel um 3 mm und prüfe, ob sich der Fuß ausrichtet und das Knie im Bereich bleibt.",
    "Your heel drops below the pedal at the bottom": "Deine Ferse sinkt unten unter das Pedal",
    "Your foot is {pfa:.0f}° heel-down at the bottom. Your knee angle ({ke:.0f}°) is in range, but a dropped heel straightens the knee, so it would read a little smaller with a level foot. If you change your ankle habit later, check the saddle height again.":
        "Dein Fuß steht unten {pfa:.0f}° mit der Ferse nach unten. Dein Kniewinkel ({ke:.0f}°) liegt im Bereich, aber eine abgesenkte Ferse streckt das Knie; mit waagerechtem Fuß wäre er etwas kleiner. Wenn du deine Fußhaltung später änderst, prüfe die Sattelhöhe neu.",
    "The angles explained": "Die Winkel erklärt",
    "{name}, {v:.0f}° (target {lo:g}–{hi:g}°). {how} If the value is low: {low} If the value is high: {high} What to change: {change}":
        "{name}, {v:.0f}° (Ziel {lo:g}–{hi:g}°). {how} Wenn der Wert niedrig ist: {low} Wenn der Wert hoch ist: {high} Das ändern: {change}",
    "Ankle, {v:+.0f}° at the bottom (typical +5 to +15°). {how} If the value is low: {low} If the value is high: {high} What to change: {change}":
        "Sprunggelenk, {v:+.0f}° unten (üblich +5 bis +15°). {how} Wenn der Wert niedrig ist: {low} Wenn der Wert hoch ist: {high} Das ändern: {change}",

    # Frontal
    "Your {side} knee drifts inward": "Dein {side} Knie wandert nach innen",
    "It moves up to {v:.0f}° toward the frame midline (flag at 10°). Check cleat rotation and wedges, foot support, and stance width.":
        "Es bewegt sich bis zu {v:.0f}° zur Rahmenmitte (Schwelle 10°). Prüfe Cleat-Rotation und Keile, Fußstütze und Q-Faktor.",
    "Your {side} knee drifts outward": "Dein {side} Knie wandert nach außen",
    "It moves up to {v:.0f}° away from the midline (flag at 10°). Check cleat rotation, stance width and pedal spacers.":
        "Es bewegt sich bis zu {v:.0f}° von der Mitte weg (Schwelle 10°). Prüfe Cleat-Rotation, Q-Faktor und Pedal-Spacer.",
    "Your legs track differently": "Deine Beine laufen unterschiedlich",
    "The two knees differ by {v:.0f}° (flag at 9°). Compare cleat set-up left and right, and consider a leg-length or flexibility difference.":
        "Die Knie unterscheiden sich um {v:.0f}° (Schwelle 9°). Vergleiche die Cleat-Einstellung links und rechts und denk an "
        "eine Beinlängen- oder Beweglichkeitsdifferenz.",
    "Your pelvis rocks side to side": "Dein Becken kippt seitlich",
    "The hip line tilts {v:.0f}° peak to peak (flag at 12°). A saddle that is a little high or too narrow is the usual cause.":
        "Die Hüftlinie kippt {v:.0f}° von Spitze zu Spitze (Schwelle 12°). Meist ist der Sattel etwas zu hoch oder zu schmal.",
    "left": "linkes",
    "right": "rechtes",

    # Snapshots
    "Leg extension (bottom of stroke)": "Beinstreckung (unterer Totpunkt)",
    "Knee bend (top of stroke)": "Kniebeugung (oberer Totpunkt)",
    "3 o'clock (power phase)": "3 Uhr (Druckphase)",
    "Back & posture analysis": "Rücken- und Haltungsanalyse",
    "Largest knee drift (front/rear view)": "Größte Knieabweichung (Ansicht vorne/hinten)",
    "Your Position": "Deine Position",
    "Knee {mm:.0f} mm ahead of pedal axle": "Knie {mm:.0f} mm vor Pedalachse",
    "Knee {mm:.0f} mm behind pedal axle": "Knie {mm:.0f} mm hinter Pedalachse",

    # Metrics, profiles, rider form
    "Knee extension (bottom of stroke)": "Kniestreckung (unten)",
    "Knee extension": "Kniestreckung",
    "How straight your leg gets at the bottom of the pedal stroke. Mostly controlled by saddle height.":
        "Wie gestreckt dein Bein unten im Tretzyklus ist. Hängt vor allem von der Sattelhöhe ab.",
    "Knee bend (top of stroke)": "Kniebeugung (oberer Totpunkt)",
    "Knee bend at top": "Kniebeugung oben",
    "How bent your knee is at the top of the stroke. Too small = knee is cramped (saddle low/forward or cranks too long).":
        "Wie stark dein Knie oben gebeugt ist. Zu klein = Knie zu eng (Sattel tief/vorne oder Kurbeln zu lang).",
    "Hip angle (most closed)": "Hüftwinkel (am geschlossensten)",
    "Hip angle at top": "Hüftwinkel oben",
    "Angle between torso and thigh at the top of the stroke. Too closed chokes breathing and power; too open is less aero.":
        "Winkel zwischen Oberkörper und Oberschenkel oben im Tretzyklus. Zu geschlossen behindert Atmung und Kraft; zu offen ist "
        "weniger aerodynamisch.",
    "Torso angle (vs. horizontal)": "Oberkörperwinkel (zur Horizontalen)",
    "Torso": "Oberkörper",
    "How low your back is. Lower = more aero, higher = more comfortable. Mostly controlled by handlebar height and reach.":
        "Wie tief dein Rücken ist. Tiefer = aerodynamischer, höher = bequemer. Hängt vor allem von Lenkerhöhe und Reach ab.",
    "Shoulder angle (arm vs. torso)": "Schulterwinkel (Arm zu Oberkörper)",
    "Shoulder": "Schulter",
    "Angle between upper arm and torso. Tells you if the bars are too close (small) or too far (large).":
        "Winkel zwischen Oberarm und Oberkörper. Zeigt, ob der Lenker zu nah (klein) oder zu weit weg (groß) ist.",
    "Elbow": "Ellbogen",
    "A slight bend absorbs road buzz. Locked-out elbows usually mean the reach is too long.":
        "Eine leichte Beugung fängt Vibrationen ab. Durchgestreckte Ellbogen bedeuten meist zu langen Reach.",
    "Endurance road": "Rennrad Endurance",
    "Road: endurance / comfort": "Rennrad: Endurance / Komfort",
    "Sportives, long rides, commuting. Comfort first.": "Radmarathons, lange Ausfahrten, Pendeln. Komfort zuerst.",
    "Race road": "Rennrad Race",
    "Road: race / aggressive": "Rennrad: Race / sportlich",
    "Racing, crits, fast group rides. Lower and longer.": "Rennen, Kriterien, schnelle Gruppenausfahrten. Tiefer und gestreckter.",
    "Triathlon / TT": "Triathlon / Zeitfahren",
    "Triathlon / Time trial": "Triathlon / Zeitfahren",
    "Aero bars, long steady efforts. Aero but sustainable.": "Aufleger, lange gleichmäßige Belastung. Aerodynamisch, aber haltbar.",
    "Gravel / MTB": "Gravel / MTB",
    "MTB / Gravel": "MTB / Gravel",
    "Off-road control, more upright, wider bars.": "Kontrolle im Gelände, aufrechter, breiterer Lenker.",
    "City / hybrid": "City / Trekking",
    "City / hybrid / commuter": "City / Trekking / Pendler",
    "Commuting and casual riding. Upright and relaxed.": "Pendeln und entspanntes Fahren. Aufrecht und locker.",
    "Limited": "Eingeschränkt",
    "Can't touch toes with straight legs": "Mit gestreckten Beinen kommst du nicht an die Zehen",
    "Average": "Durchschnittlich",
    "Fingertips reach toes": "Fingerspitzen erreichen die Zehen",
    "Flexible": "Beweglich",
    "Palms reach the floor": "Handflächen erreichen den Boden",
    "Front of knee": "Vorderes Knie",
    "Back of knee": "Kniekehle",
    "Lower back": "Unterer Rücken",
    "Neck & shoulders": "Nacken & Schultern",
    "Hands or wrists": "Hände oder Handgelenke",
    "Saddle discomfort": "Sattelbeschwerden",

    "the crank circle ({v})": "den Kurbelkreis ({v})",
    "your height ({v})": "deine Körpergröße ({v})",

    # PDF
    "In range": "Im Bereich",
    "Borderline": "Grenzwertig",
    "Adjust": "Anpassen",
    "n/a": "k. A.",
    "Good": "Gute",
    "Fair": "Mittlere",
    "Poor": "Schlechte",
    "video": "Video",
    "photo": "Foto",
    "front/rear video": "Video vorne/hinten",
    "Rider: {name}   |   ": "Fahrer: {name}   |   ",
    "Visual assessment": "Bildauswertung",
    "Measured angles": "Gemessene Winkel",
    "What to adjust (in this order)": "Was du anpassen solltest (in dieser Reihenfolge)",
    "Fit calculations": "Fit-Berechnungen",
    "Cadence {c:.0f} rpm": "Trittfrequenz {c:.0f} U/min",
    "{n} pedal strokes modelled": "{n} Kurbelumdrehungen modelliert",
    "{g} capture quality": "{g} Aufnahmequalität",
    "Metric": "Messwert",
    "Value (95% range)": "Wert (95-%-Bereich)",
    "Target range": "Zielbereich",
    "Status": "Status",
    "Back & posture": "Rücken & Haltung",
    "Capture quality notes": "Hinweise zur Aufnahme",
    "Coach notes": "Coach-Notizen",
    "Crank length: {c:g} mm instead of {now:g} mm, with the saddle {dh:+.0f} mm, is predicted to give a {hip:.0f}° hip angle and {kf:.0f}° knee bend at the top.":
        "Kurbellänge: {c:g} mm statt {now:g} mm, mit Sattel {dh:+.0f} mm, ergibt laut Modell oben {hip:.0f}° Hüftwinkel und "
        "{kf:.0f}° Kniebeugung.",
    "Crank length by tibia length (41 %, Martin & Spirduso 2001, for peak power): {c:.0f} mm.":
        "Kurbellänge nach Tibialänge (41 %, Martin & Spirduso 2001, für Maximalleistung): {c:.0f} mm.",
    "Hip joint {x:.0f} mm behind and {y:.0f} mm above the bottom bracket.": "Hüftgelenk {x:.0f} mm hinter und {y:.0f} mm über dem Tretlager.",
    "Hands {x:.0f} mm ahead of the hip, {d:.0f} mm below it (drop).": "Hände {x:.0f} mm vor der Hüfte, {d:.0f} mm darunter (Überhöhung).",
    "Hands {x:.0f} mm ahead of the hip, {d:.0f} mm above it.": "Hände {x:.0f} mm vor der Hüfte, {d:.0f} mm darüber.",
    "Reach it in 3–5 mm steps.": "In Schritten von 3–5 mm annähern.",
    "Saddle height (BB to saddle top): now {now:.0f} mm, target {tgt:.0f} mm.": "Sattelhöhe (Tretlager bis Satteloberkante): jetzt {now:.0f} mm, Ziel {tgt:.0f} mm.",
    "Inseam formulas: LeMond {l:.0f} mm, Hamley {h:.0f} mm (BB to saddle top). Static starting points only.":
        "Schrittlängen-Formeln: LeMond {l:.0f} mm, Hamley {h:.0f} mm (Tretlager bis Satteloberkante). Nur statische Ausgangswerte.",
    "Ankle at the bottom of the stroke: {b:+.0f}° (+ = toe down), range {r:.0f}° over the stroke.":
        "Sprunggelenk unten im Tretzyklus: {b:+.0f}° (+ = Fußspitze nach unten), Bewegungsumfang {r:.0f}° über die Umdrehung.",
    "Aero estimate: frontal area {a:.2f} m², about {p:.0f} W of air drag at {v:.0f} km/h; 5° lower torso saves about {s:.0f} W. Rough estimate (Heil 2001, assumed Cd 0.7).":
        "Aero-Schätzung: Stirnfläche {a:.2f} m², etwa {p:.0f} W Luftwiderstand bei {v:.0f} km/h; 5° tieferer Oberkörper spart "
        "etwa {s:.0f} W. Grobe Schätzung (Heil 2001, angenommener Cd 0,7).",
    "BikeFit  |  Bike Fit Report": "BikeFit  |  Bikefitting-Bericht",
    "BikeFit - open-source bike fitting": "BikeFit - Open-Source-Bikefitting",
    "Page {n}  -  2D video estimate, not medical advice.": "Seite {n}  -  2D-Videoschätzung, keine medizinische Beratung.",
    "Style: {style}   |   {date}   |   Source: {src}": "Stil: {style}   |   {date}   |   Quelle: {src}",
    "Fit score: {s}/100": "Fit-Score: {s}/100",
    "Everything measured is within range for this style. If you're comfortable, keep it!":
        "Alle Messwerte liegen im Bereich für diesen Stil. Wenn du bequem sitzt, lass es so!",
    "{label}: back curve {r:.1f}% of back length{bulge}, rounded in {p:.0f}% of frames":
        "{label}: Rückenwölbung {r:.1f} % der Rückenlänge{bulge}, rund in {p:.0f} % der Bilder",
    "Posture score: {s}/100": "Haltungs-Score: {s}/100",
    "Avg stroke {a:.2f} s   |   fastest stroke {fn} ({fd:.2f} s)   |   slowest stroke {sn} ({sd:.2f} s)   |   variation {cv:.0f}%":
        "Ø Umdrehung {a:.2f} s   |   schnellste {fn} ({fd:.2f} s)   |   langsamste {sn} ({sd:.2f} s)   |   Schwankung {cv:.0f} %",
    # Measurement lab: evidence and uncertainty (src/evidence.py)
    "Published study": "Publizierte Studie",
    "Practitioner reference": "Praxisreferenz",
    "Estimate": "Schätzung",
    "Clearly in range": "Sicher im Zielbereich",
    "Clearly outside": "Sicher außerhalb",
    "Within measurement uncertainty of a limit": "Grenze liegt im Messfehler",
    "Uncertainty not available": "Messunsicherheit nicht bestimmbar",
    "Holmes method, joint-angle averages (PMC9219349)": "Holmes-Methode, mittlere Gelenkwinkel (PMC9219349)",
    "Fonda, Sarabon & Li 2014, J Sports Sci 32:940-6: dynamic vs static knee angle; 2D video reads about 2.2° lower than 3D motion capture":
        "Fonda, Sarabon & Li 2014, J Sports Sci 32:940-6: dynamischer vs. statischer Kniewinkel; 2D-Video misst "
        "etwa 2,2° weniger als 3D-Bewegungsanalyse",
    "Burt P. Bike Fit. Bloomsbury, 2014": "Burt P. Bike Fit. Bloomsbury, 2014",
    "Practitioner joint-angle ranges (bikefitadviser.com)": "Gelenkwinkel-Bereiche aus der Praxis (bikefitadviser.com)",
    "Barratt et al. 2016, crank length and hip/knee flexion": "Barratt et al. 2016, Kurbellänge und Hüft-/Kniebeugung",
    "Weir 2005, J Strength Cond Res 19:231-40: ICC, SEM and minimal detectable change":
        "Weir 2005, J Strength Cond Res 19:231-40: ICC, SEM und kleinste nachweisbare Veränderung",

    # Measurement lab: finding report (src/befund.py)
    "Side-view video": "Video von der Seite",
    "Single photo": "Einzelfoto",
    "good quality": "gut",
    "fair quality": "mittel",
    "poor quality": "schwach",
    "Position check for {p}. Complaints: {c}.": "Positionsprüfung für {p}. Beschwerden: {c}.",
    "none reported": "keine angegeben",
    "Recording": "Aufnahme",
    "Pose model": "Posenmodell",
    "Duration": "Dauer",
    "{s:.1f} s, {n} frames": "{s:.1f} s, {n} Bilder",
    "Pedal strokes modelled": "Modellierte Kurbelumdrehungen",
    "Cadence": "Trittfrequenz",
    "{c:.0f} rpm": "{c:.0f} U/min",
    "Scale from": "Maßstab aus",
    "Capture quality": "Aufnahmequalität",
    "Uncertainty": "Messunsicherheit",
    "95 % interval from this fit's stroke model, widened to ±1.96 SEM from your repeatability study where that is larger.":
        "95-%-Intervall aus dem Umdrehungsmodell dieser Messung, erweitert auf ±1,96 SEM aus deiner "
        "Wiederholbarkeitsstudie, wo dieser Wert größer ist.",
    "95 % interval from this fit's stroke model (bootstrap over pedal strokes). No repeatability study yet, so re-filming scatter is not included.":
        "95-%-Intervall aus dem Umdrehungsmodell dieser Messung (Bootstrap über die Kurbelumdrehungen). Noch keine "
        "Wiederholbarkeitsstudie, die Streuung bei erneutem Filmen ist daher nicht enthalten.",
    "A single photo has no stroke model, so no uncertainty can be given.":
        "Ein Einzelfoto hat kein Umdrehungsmodell, daher lässt sich keine Messunsicherheit angeben.",
    "{a} of {n} readings are clearly in range, {b} clearly outside, {c} too close to a limit to call.":
        "{a} von {n} Messwerten liegen sicher im Zielbereich, {b} sicher außerhalb, {c} zu nah an einer Grenze für "
        "eine klare Aussage.",
    "below": "unterhalb",
    "above": "oberhalb",
    "{m} is clearly {side} the target: {v:.1f}° (±{u:.1f}°), target {lo:g}–{hi:g}°.":
        "{m} liegt sicher {side} des Zielbereichs: {v:.1f}° (±{u:.1f}°), Ziel {lo:g}–{hi:g}°.",
    "{m}: {v:.1f}° is within the measurement uncertainty (±{u:.1f}°) of a limit. Film again before changing anything for this reading.":
        "{m}: {v:.1f}° liegt innerhalb der Messunsicherheit (±{u:.1f}°) an einer Grenze. Vor einer Änderung wegen "
        "dieses Werts erneut filmen.",
    "The target range for {m} is an estimate without a published source. Only act on it if you have complaints.":
        "Der Zielbereich für {m} ist eine Schätzung ohne publizierte Quelle. Nur bei Beschwerden danach handeln.",
    "Capture quality is poor, so this finding is only a rough orientation.":
        "Die Aufnahmequalität ist schwach, dieser Befund ist daher nur eine grobe Orientierung.",
    "After a change, film again. Changes in knee extension below {m:.1f}° cannot be told apart from measurement noise (MDC95 from your repeatability study).":
        "Nach einer Änderung erneut filmen. Änderungen der Kniestreckung unter {m:.1f}° sind vom Messrauschen nicht zu "
        "unterscheiden (MDC95 aus deiner Wiederholbarkeitsstudie).",
    "For a reliable before/after comparison, film three clips without changing the bike (set the camera up again in between) and save them as a repeatability study.":
        "Für einen belastbaren Vorher-nachher-Vergleich drei Clips ohne Änderung am Rad filmen (Kamera dazwischen neu "
        "aufstellen) und als Wiederholbarkeitsstudie speichern.",
    "Re-test after a few rides with the new setting: same camera position, same bike on the same trainer, steady {lo}–{hi} rpm.":
        "Kontrollmessung nach einigen Fahrten mit der neuen Einstellung: gleiche Kameraposition, gleiches Rad auf "
        "demselben Rollentrainer, gleichmäßig {lo}–{hi} U/min.",
    # Finding report PDF (src/report.py)
    "MEASUREMENT LAB": "MESSLABOR",
    "2D video measurement. Not a medical diagnosis; comfort and pain-free riding come first.":
        "2D-Videomessung. Keine medizinische Diagnose; Komfort und schmerzfreies Fahren gehen vor.",
    "Bike fit finding report": "Befundbericht Sitzposition",
    "Fit score {s}/100": "Fit-Score {s}/100",
    "Reading": "Messwert",
    "Value ± 95 %": "Wert ± 95 %",
    "Target": "Ziel",
    "Rating": "Bewertung",
    "Certainty": "Sicherheit",
    "Evidence": "Evidenz",
    "clearly in": "sicher im Ziel",
    "clearly out": "sicher außerhalb",
    "at a limit": "an der Grenze",
    "Study": "Studie",
    "Practice": "Praxis",
    "Appendix: key frames": "Anhang: Schlüsselbilder",
    "{label}: back curve {r:.1f}% of back length, rounded in {p:.0f}% of frames":
        "{label}: Rückenwölbung {r:.1f} % der Rückenlänge, rund in {p:.0f} % der Bilder",
    "Question": "Fragestellung",
    "Riding style": "Fahrstil",
    "Goal": "Ziel der Position",
    "Flexibility": "Beweglichkeit",
    "Complaints": "Beschwerden",
    "Method": "Methodik",
    "Findings": "Befund",
    "No published ranges exist for this riding style; all targets are estimates.":
        "Für diesen Fahrstil gibt es keine publizierten Bereiche; alle Zielwerte sind Schätzungen.",
    "Assessment": "Beurteilung",
    "No side-view angles could be measured.": "Es konnten keine Winkel in der Seitenansicht gemessen werden.",
    "Plan": "Empfehlung",
    "Nothing to change for this riding style. If you ride comfortably, leave the position as it is.":
        "Für diesen Fahrstil gibt es nichts zu ändern. Wenn du bequem fährst, lass die Position so.",
    "Follow-up": "Verlaufskontrolle",
    "References": "Literatur",
    "Smoothing": "Glättung",
    "Zero-phase Butterworth low-pass at {f:.1f} Hz (Winter's residual analysis, at least four harmonics of the cadence)":
        "Nullphasiger Butterworth-Tiefpass bei {f:.1f} Hz (Residualanalyse nach Winter, mindestens vier Harmonische "
        "der Trittfrequenz)",
    "Savitzky-Golay, 0.12 s window": "Savitzky-Golay, 0,12-s-Fenster",
    "No readings to assess": "Keine Messwerte zu beurteilen",
    "{n} outside the target: {m}": "{n} außerhalb des Ziels: {m}",
    "In range, {n} at a limit: film again before changing {m}": "Im Ziel, {n} an der Grenze: vor einer Änderung an {m} erneut filmen",
    "Single photo: readings without uncertainty": "Einzelfoto: Messwerte ohne Messunsicherheit",
    "All readings clearly in range": "Alle Messwerte sicher im Zielbereich",
    "95 % interval from this fit's stroke model, widened to ±1.96 SEM from the validation study over several riders where that is larger.":
        "95-%-Intervall aus dem Umdrehungsmodell dieser Messung, erweitert auf ±1,96 SEM aus der Validierungsstudie "
        "mit mehreren Fahrern, wo dieser Wert größer ist.",
    "After a change, film again. Changes in knee extension below {m:.1f}° cannot be told apart from measurement noise (MDC95 from the validation study).":
        "Nach einer Änderung erneut filmen. Änderungen der Kniestreckung unter {m:.1f}° sind vom Messrauschen nicht zu "
        "unterscheiden (MDC95 aus der Validierungsstudie).",

    # Setup log (src/setups.py)
    "Saddle height (BB to saddle top)": "Sattelhöhe (Tretlager bis Satteloberkante)",
    "Saddle setback (saddle nose behind BB)": "Sattelversatz (Sattelspitze hinter dem Tretlager)",
    "Saddle tilt (+ = nose up)": "Sattelneigung (+ = Spitze hoch)",
    "Stem length": "Vorbaulänge",
    "Stem angle": "Vorbauwinkel",
    "Spacers under the stem": "Spacer unter dem Vorbau",
    "Crank length": "Kurbellänge",
    "Cleats": "Cleats",
    "Note": "Notiz",
    "Enter a date as YYYY-MM-DD.": "Gib ein Datum im Format JJJJ-MM-TT ein.",
    "The date lies in the future.": "Das Datum liegt in der Zukunft.",
    "{f}: enter a number.": "{f}: Gib eine Zahl ein.",
    "{f}: enter a value between {lo:g} and {hi:g} {u}.": "{f}: Gib einen Wert zwischen {lo:g} und {hi:g} {u} ein.",
    "Enter at least one value or a note.": "Gib mindestens einen Wert oder eine Notiz ein.",

    # Training data (src/befund.py)
    "{p:.0f} W": "{p:.0f} W",
    "heart rate {h:.0f}": "Herzfrequenz {h:.0f}",
    "Load during the clip": "Belastung im Clip",
    "(training file)": "(Trainingsdatei)",
    "Cadence from the video ({v:.0f} rpm) and from the training file ({f:.0f} rpm) differ. Check the time alignment of the training data.":
        "Trittfrequenz aus dem Video ({v:.0f} U/min) und aus der Trainingsdatei ({f:.0f} U/min) weichen ab. Prüfe die "
        "zeitliche Zuordnung der Trainingsdaten.",

    # Fatigue comparison (src/befund.py)
    "Back curve": "Rückenwölbung",
    "Pelvic rock": "Beckenhub",
    "Towards the end, {m} changes by {d:+.1f}° ({a:.1f}° to {b:.1f}°), more than measurement noise.":
        "Gegen Ende ändert sich {m} um {d:+.1f}° ({a:.1f}° auf {b:.1f}°), mehr als das Messrauschen.",
    "Position holds: no angle changes from the start to the end of the clip beyond measurement noise.":
        "Die Position hält: Kein Winkel ändert sich vom Anfang zum Ende des Clips über das Messrauschen hinaus.",
    "The back rounds more towards the end ({a:.1f} % to {b:.1f} % of back length).":
        "Der Rücken rundet sich gegen Ende stärker ({a:.1f} % auf {b:.1f} % der Rückenlänge).",
    "Fatigue comparison": "Ermüdungsvergleich",
    "{a1}–{a2} against {b1}–{b2} of a {c} min clip": "{a1}–{a2} gegen {b1}–{b2} eines {c}-min-Clips",
    "A fatigue analysis needs a clip of at least {m:.0f} minutes (this one is {s:.0f} s). Film longer, or use the standard analysis.":
        "Für die Ermüdungsanalyse braucht es einen Clip von mindestens {m:.0f} Minuten (dieser hat {s:.0f} s). Filme länger "
        "oder nutze die Standardanalyse.",
}
