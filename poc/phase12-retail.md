# Phase 1.2 retail PS5 test sheet

[Українська версія](phase12-retail.uk.md)

**Phase 3 base-game regression route.** Use F4UABase for the pending observations. The standalone Phase 1.2 probe is superseded. Use a private copy of this sheet for each console build and locale. Supply the ESP SHA-256, tester/date, native PS5 app version, console model, region, game and console languages, subtitle settings, enabled Creations/load order, Creation version and save names. Keep screenshots, video and account identifiers under `local/`. The earlier retail pass applies to the [one-item probe](retail-test.md).

For the active base-game route, use the matching build's installation instructions. [Phase 5.1](../docs/phase51.md) · [Phase 5.1.1](../docs/phase511.md)

## Archived standalone probe installation

1. **On the PC**, open PowerShell in the repository root and run the command below using the same Python as the build. It copies the [verified ESP](../docs/phase12.md) from `build/F4UAExtended.esp` into the game's `Data` folder and verifies the installed bytes. Running it again verifies the existing copy. To choose another Steam library, add `--data 'E:\SteamLibrary\steamapps\common\Fallout 4\Data'`.

   ```powershell
   & 'D:\Programs\Python3.10\python.exe' .\tools\install_phase12.py
   ```

2. **In Creation Kit**, close and reopen the plug-in list if it was already open. Select **F4UAExtended.esp** from the list. If the file is still missing, reopen CK and check that its game's `Data` path matches the one printed by the script.
3. For an authorized private upload of the F4UA text, sign in to the same Bethesda.net account as in Phase 1.1. Use **File → Upload Plugin and Archives to Bethesda.net → Create New Creation** for a separate Phase 1.2 entry. Select **PlayStation** and **F4UAExtended.esp**. Leave **Upload as Light Master**, **Include Archives** and **Include Extra Files** unchecked. After upload, record the Content ID privately and confirm the processed PS5 build and **Unpublished** status in Creations Admin. Public publication requires separate explicit approval. [Bethesda upload instructions](https://help.bethesda.net/app/answers/detail/a_id/33438/)
4. **On PS5**, open the native Fallout 4 → **Creations** under the same linked account. Open the Phase 1.2 entry in your library and choose **Download**. Under **Load Order**, disable the Phase 1.1 glyph probe. For the four-run test, capture the English baseline first, then enable Phase 1.2 and record the installed version.

## Prepare the four runs

1. Prepare manual saves with English voice and game text, both **Dialogue Subtitles** and **General Subtitles** enabled under Settings → Display, the Phase 1.1 probe disabled and other conflicting Creations disabled. Use an expendable character or copies of saves. Keep checkpoints before each one-time interaction, including the nursery book and the first visit to the Institute. A late-game save that has finished the conversation cannot replay it.
2. With the candidate disabled, follow each row and capture the English baseline. Reload the appropriate original checkpoint for every run. Set aside the private `build/phase12-expected.csv` from the [verified build](../docs/phase12.md). Filter by FormID and field to compare English and Ukrainian text, line breaks and punctuation. Keep it off the console.
3. Enable the installed Phase 1.2 Creation and run the table. Fully **Close Game** from the PS5 switcher, relaunch, confirm the Creation is enabled and repeat from the same checkpoints. Finally disable Phase 1.2 in Creations, fully close and relaunch again, then replay the same checkpoints to verify English labels and voice. Preserve the original test saves through all four runs.

## Observation route

| Form and screen | Save point and action | Compare or record |
| --- | --- | --- |
| MISC `0000000A` · Pip-Boy | At Sanctuary, load a save with a bobby pin, such as the Phase 1.1 inventory save. Open INV → MISC and highlight the pin stack. | `FULL`, stack count, weight 0 and base value 1. The expected name is the F4UA row. |
| ARMO `0007C70C` · Pip-Boy | Vault 111 cryogenic room. Open the spouse's pod using its release, interact with the spouse to obtain the ring, then inspect INV → APPAREL once the Pip-Boy is available. A save with the two rings already acquired also works. | Inspect the spouse's ring. The player's own ring is a different form (`0008925C`) with the same English name. Compare both entries, value, weight and equip behavior. [Ring location](https://fallout.fandom.com/wiki/Wedding_ring_(Fallout_4)) |
| NPC_ `000179FF` · activation prompt | In postwar Sanctuary, approach Codsworth outside the player’s old home before starting the neighborhood search. Aim the crosshair at him. | Actor name in the activation prompt, then normal conversation. The prewar robot is a different base form. Record clipping or trailing spacing. |
| MESG `0015E019` · message box | Save before using the You're SPECIAL! book. Enter Shaun's nursery in the ruined player home and activate the book on the floor under the dresser. | Compare message body, visible title and each available choice against `DESC`, `FULL` and the ordered `ITXT` rows. The game filters buttons by current attributes. Pick the no-change option or reload. [Sanctuary item locations](https://fallout.fandom.com/wiki/Sanctuary_Hills) |
| LCTN `0001F228` · settlement chooser | Claim Sanctuary at the red workbench across from the old home. With Sanctuary available, enter workshop mode at a **different owned settlement** such as Red Rocket. Select an ordinary movable settler there, choose **Move**, inspect Sanctuary in the destination list and cancel. | Capture the destination label and the baseline menu at the same position. The world-map marker has its own short label. If the chooser also uses another name, record the actual label and leave the LCTN surface unconfirmed. [Workshop and location IDs](https://www.nexusmods.com/fallout4/articles/5470) |
| PERK `0004A0AB` · perk chart | Open the Pip-Boy perk chart with rank 1 of Toughness still unpurchased. In the **Endurance** column highlight the first perk below the attribute. | Compare the rank-1 title and description. Record the damage-resistance figure and displayed rank. Close without spending a point. |
| WEAP `000EEBED` · Pip-Boy | At Sandy Coves Convalescent Home, take one fragmentation grenade from the floor in Gladys' room on the north side. Alternatively prepare a save with an ordinary frag grenade already in inventory. Open INV → WEAPONS and highlight it. | `FULL` plus count, displayed damage, weight and value on the same character. [Fixed pickup location](https://fallout.fandom.com/wiki/Fragmentation_grenade_(Fallout_4)) |
| BOOK `001C2294` · reader | Diamond City, Valentine Detective Agency, ground floor. Look under the bed beside the hot plate and ammo can. Activate the Mysterious Stranger case file and read through the final page. | Compare title `FULL` and body `DESC`. Inspect wrapping, page navigation, missing glyphs and markup leaking onto the page. Placed reference `001C2296` is in `DmndValentines01`. [Note location](https://fallout.fandom.com/wiki/The_Mysterious_Stranger_(note)) |
| QUST `000229EC` · Pip-Boy DATA → QUESTS | Save before using the signal interceptor at the end of The Molecular Level. Teleport into the Institute. Before entering the elevator, open the quest list and select Institutionalized. | Compare the quest title, stage-10 journal text when displayed, and objective `Objective[10].NNAM`. Enter the elevator and confirm normal progression. Additional mapped objective indices are 150, 160 and 180 and depend on subsequent choices. |
| DIAL `001982CE` · first conversation with Father | Continue down to the glass-walled room with the child. Speak to the child and wait for Father to enter, deactivate the child and greet you. At the choice that demands the real Shaun, capture the **whole wheel before selecting**. | Compare separately with `DIAL.FULL` (`000290A2`) and `INFO.RNAM` (`00029105`). If the wheel displays RNAM, record the prompt and mark the topic title **masked / unobserved**. The prompt cannot prove that FULL rendered. Scene `MQ207NewShaunStartScene` references this topic. |
| INFO `001982E0` · spoken line | At that wheel, select the demand for Shaun and let the player character finish speaking. Capture a clip with game audio, the choice and the following reply. Reload the pre-conversation save for each replay. | Match the spoken English line to the English `Response[1].NAM1` entry, and the on-screen subtitle to its Ukrainian entry `00029133`. Record voice variant, onset, cutoff, lip movement, subtitle clipping, and whether Father replies and the scene advances. Compare audio with the disabled run. [Dialogue context](https://fallout.fandom.com/wiki/MQMomVoice.txt/MQ) |

## Evidence and result

Record **Pass**, **Fail**, **Unobserved** or **Pending** per cell. Use the private evidence reference to identify the relevant screenshot or video timestamp. For the INFO row, record English audio and subtitle text as separate observations. A missing trigger, hidden field or silent clip leaves that observation open.

| Record / observation | English baseline | Enabled | Cold relaunch | Disabled / restored | Evidence or defect |
| --- | --- | --- | --- | --- | --- |
| MISC | — | — | — | — | — |
| ARMO | — | — | — | — | — |
| NPC_ | — | — | — | — | — |
| MESG body / buttons | — | — | — | — | — |
| LCTN destination | — | — | — | — | — |
| PERK name / description | — | — | — | — | — |
| WEAP | — | — | — | — | — |
| BOOK title / body | — | — | — | — | — |
| QUST title / objective | — | — | — | — | — |
| DIAL topic title | — | — | — | — | — |
| INFO wheel prompt / subtitles | — | — | — | — | — |
| INFO English voice / scene continuation | — | — | — | — | — |

Record an overall retail pass only for surfaces demonstrated on the native console with the expected text, baseline gameplay values, English audio where applicable, persistence after relaunch and restoration after disabling. List any masked or unobserved fields explicitly.
