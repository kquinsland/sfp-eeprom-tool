# Seeking to answer what's the diff between SFP EEPROM

> [!NOTE]
> // note here about hashes changing because the DDM data changes in real time / no two dumps are identical...

## Captures

### SFP Wizard

Let's start with the SFP Wizard dump:

```shell
# First, install the tool
❯ go install github.com/vitaminmoo/sfpw-tool@latest
# And confirm we can see the device
❯ sfpw-tool device info
Scanning for SFP Wizard
Connecting to DE:AD:BE:EF:CA:FE...
Connected!
{
  "id": "F00DBABEB33F",
  "type": "USFPW",
  "fwv": "1.0.5",
  "bomId": "10652-8",
  "proId": "9487-1",
  "state": "app",
  "name": "Sfp Wizard"
}
```

That's good!
Then try to dump:

```shell
❯ sfpw-tool module read bin-dumps/FTLX8571D3BCL-ARH01A2-fromSFP.01.bin --verbose
Scanning for SFP Wizard
  Found: 'UACC-SFP-Wizard' (DE:AD:BE:EF:CA:FE)
Connecting to DE:AD:BE:EF:CA:FE...
Connected!
[DEBUG] Discovering services...
[DEBUG] Found SFP service: 8e60f02e-f699-4865-b83f-f40501752184
[DEBUG] Found characteristic: 9280f26c-a56f-43ea-b769-d5d732e1ac67
[DEBUG] Found characteristic: dc272a22-43f2-416b-8fa5-63a071542fac
[DEBUG] Found characteristic: d587c47f-ac6e-4388-a31c-e6cd380ba043
[DEBUG] Device MAC: F00DBABEB33F
[DEBUG] JSON request: {"type":"httpRequest","id":"00000000-0000-0000-0000-000000000001","timestamp":1772923088906,"method":"POST","path":"/api/1.0/F00DBABEB33F/xsfp/sync/cancel","headers":{}}
[DEBUG] Writing 171 bytes...
0000  00 ab 00 01 03 01 01 01  00 00 00 00 8b 78 9c 6c  |.............x.l|
0010  cc 4d ce 82 30 10 87 f1  bb fc d7 7d df b6 60 f8  |.M..0......}..`.|
0020  e8 25 34 ea 05 86 32 a4  24 82 a3 1d 13 09 e1 ee  |.%4...2.$.......|
0030  c6 84 a5 bf c5 b3 7c 56  e8 22 8c 80 a4 2a 67 7e  |......|V."...*g~|
0040  bc 38 2b 0c c6 1e 01 6e  f7 f7 23 3b 0f 03 1d 27  |.8+....n..#;...'|
0050  ce 4a 93 20 f8 ba 2e da  a2 74 4d d3 ba ca 60 62  |.J. .....tM...`b|
0060  4d f7 ef e9 74 bc 5c 61  20 a4 09 01 96 64 b4 fe  |M...t.\a ....d..|
0070  df 59 1f 2b f2 5d 3d 74  ee 50 da 77 1e c4 e6 65  |.Y.+.]=t.P.w...e|
0080  8e 36 d2 1c f9 06 83 c4  d4 f3 33 23 ac db f6 09  |.6........3#....|
0090  00 00 ff ff 1e f1 2f ab  02 01 01 00 00 00 00 0b  |....../.........|
00a0  78 9c 01 00 00 ff ff 00  00 00 01                 |x..........|
[DEBUG] Notification received: 146 bytes (total so far: 0)
0000  00 92 00 01 03 01 01 00  00 00 00 00 7b 7b 22 69  |............{{"i|
0010  64 22 3a 22 30 30 30 30  30 30 30 30 2d 30 30 30  |d":"00000000-000|
0020  30 2d 30 30 30 30 2d 30  30 30 30 2d 30 30 30 30  |0-0000-0000-0000|
0030  30 30 30 30 30 30 30 31  22 2c 22 74 79 70 65 22  |00000001","type"|
0040  3a 22 68 74 74 70 52 65  73 70 6f 6e 73 65 22 2c  |:"httpResponse",|
0050  22 74 69 6d 65 73 74 61  6d 70 22 3a 31 37 37 32  |"timestamp":1772|
0060  39 32 33 30 38 38 39 30  36 2c 22 73 74 61 74 75  |923088906,"statu|
0070  73 43 6f 64 65 22 3a 34  30 34 2c 22 68 65 61 64  |sCode":404,"head|
0080  65 72 73 22 3a 7b 7d 7d  02 01 00 00 00 00 00 02  |ers":{}}........|
0090  7b 7d                                             |{}|
[DEBUG] Expected total length: 146 bytes
[DEBUG] Response complete: 146/146 bytes
2026/03/07 14:38:09 unexpected status from sync cancel: 404
```

Hmm.
Probably an issues with the old firmware?
Let's update it, especially now that it appears that [1.1.3 now actually tries every password in the DB](https://github.com/vitaminmoo/sfpw-tool/blob/main/doc/HOW_TO_DOWNGRADE_AND_WHY_NOT_TO.md#what-about-unlisted-modules):

```shell
❯ sfpw-tool fw download
Found 4 firmware version(s) available:
# <...>
❯ sfpw-tool fw update ~/.local/share/sfpw-tools/firmware/sfpw_v1.1.3.bin
```

After ~10 min to update, try dumping again:

```shell
❯ sfpw-tool module read bin-dumps/FTLX8571D3BCL-ARH01A2-fromSFP.01.bin --verbose
Scanning for SFP Wizard
  Found: 'Sfp Wizard' (DE:AD:BE:EF:CA:FE)
Connecting to DE:AD:BE:EF:CA:FE...
Connected!
[DEBUG] Discovering services...
# <...>
[DEBUG] Device MAC: F00DBABEB33F
[DEBUG] JSON request: {"type":"httpRequest","id":"00000000-0000-0000-0000-000000000001","timestamp":1772924532863,"method":"POST","path":"/api/1.0/F00DBABEB33F/xsfp/sync/cancel","headers":{}}
[DEBUG] Writing 171 bytes...
0000  00 ab 00 01 03 01 01 01  00 00 00 00 8b 78 9c 6c  |.............x.l|
# <...>
0080  65 72 73 22 3a 7b 7d 7d  02 01 00 00 00 00 00 02  |ers":{}}........|
0090  7b 7d                                             |{}|
[DEBUG] Expected total length: 146 bytes
[DEBUG] Response complete: 146/146 bytes
[DEBUG] JSON request: {"type":"httpRequest","id":"00000000-0000-0000-0000-000000000002","timestamp":1772924532968,"method":"GET","path":"/api/1.0/F00DBABEB33F/xsfp/module/start","headers":{}}
[DEBUG] Writing 172 bytes...
0000  00 ac 00 02 03 01 01 01  00 00 00 00 8c 78 9c 6c  |.............x.l|
# <...>
00f0  35 31 32 7d                                       |512}|
[DEBUG] Expected total length: 244 bytes
[DEBUG] Response complete: 244/244 bytes
[DEBUG] JSON request: {"type":"httpRequest","id":"00000000-0000-0000-0000-000000000003","timestamp":1772924533120,"method":"GET","path":"/api/1.0/F00DBABEB33F/xsfp/module/data","headers":{}}
[DEBUG] Writing 193 bytes...
0000  00 c1 00 03 03 01 01 01  00 00 00 00 88 78 9c 6c  |.............x.l|
# <...>
00c0  89                                                |.|
[DEBUG] Notification received: 512 bytes (total so far: 0)
0000  02 90 00 02 03 01 01 00  00 00 00 00 7b 7b 22 69  |............{{"i|
# <...>
01f0  10 16 82 e0 00 99 00 00  00 00 00 00 00 00 b2 00  |................|
[DEBUG] Expected total length: 656 bytes
[DEBUG] Notification received: 144 bytes (total so far: 512)
0000  05 40 00 00 05 40 00 00  ff ff ff ff ff ff ff 01  |.@...@..........|
# <...>
0080  00 00 00 00 00 00 00 00  00 00 00 00 00 00 00 00  |................|
[DEBUG] Response complete: 656/656 bytes
Saved to store: e03b564eb7bd (new)
Saved to file: bin-dumps/FTLX8571D3BCL-ARH01A2-fromSFP.01.bin

Module info:
  Vendor: FINISAR CORP.
  Part:   FTLX8571D3BCL
  S/N:    ARH01A2
```

That appears to have worked. What did we get?

```shell
❯ ./sfp.py parse --input-file bin-dumps/FTLX8571D3BCL-ARH01A2-fromSFP.01.bin
source: bin-dumps/FTLX8571D3BCL-ARH01A2-fromSFP.01.bin
layout: per-module
base_address: 0x50
addresses: 0x50, 0x51
identifier: SFP/SFP+/SFP28 (0x03)
vendor: FINISAR CORP.
model: FTLX8571D3BCL
revision: A
serial: ARH01A2
date_code: 140421
cc_base: stored=0x48 calculated=0x48 valid=True
cc_ext: stored=0xb0 calculated=0xb0 valid=True
monitoring_type: 0x00
enhanced_options: 0x00
compliance: 0x00
```

### Dump with `sfp.py`

```shell
❯ ./sfp.py dump --attempt-unlock false
2026-03-07T23:36:01.017540Z [info     ] dump.completed                 files=['/home/karl/Projects/sfp-eeprom-tool/bin-dumps/FTLX8571D3BCL-ARH01A2-locked-59e297fe36f3dcaf6c726ada67bc2a53e68517a0.bin']
```

And with the unlock?

```shell
❯ ./sfp.py dump --attempt-unlock true
2026-03-07T23:36:16.221147Z [debug    ] dump.password_map_loaded       entry_count=2 password_map_file=passwords/passwords.yaml
2026-03-07T23:36:16.221288Z [debug    ] dump.password_candidates_resolved candidate_count=0 model=FTLX8571D3BCL password_map_file=passwords/passwords.yaml vendor='FINISAR CORP.'
2026-03-07T23:36:16.221351Z [warning  ] dump.unlock_not_attempted      model=FTLX8571D3BCL password_map_file=passwords/passwords.yaml reason=no_password_candidate_found vendor='FINISAR CORP.'
2026-03-07T23:36:16.455779Z [info     ] dump.completed                 files=['/home/karl/Projects/sfp-eeprom-tool/bin-dumps/FTLX8571D3BCL-ARH01A2-locked-59e297fe36f3dcaf6c726ada67bc2a53e68517a0.bin']
```

Hmm, looks like the unlock failed.
Let's see if we can crack it:

```shell
❯ ./sfp.py crack
2026-03-07T23:36:42.332659Z [debug    ] crack.dictionary_loaded        candidate_count=30 dictionary_file=passwords/guesses.yaml
2026-03-07T23:36:42.332748Z [debug    ] crack.password_attempt         attempted=1 password='[0x9b, 0xb0, 0x3d, 0xfa]' source=dictionary
2026-03-07T23:36:42.704076Z [debug    ] dump.unlock_candidate_selected password='[0x9b, 0xb0, 0x3d, 0xfa]' source=cli
2026-03-07T23:36:42.704191Z [debug    ] dump.unlock_attempt_started    password='[0x9b, 0xb0, 0x3d, 0xfa]' verify=True
2026-03-07T23:36:42.840986Z [info     ] dump.unlock_succeeded          password='[0x9b, 0xb0, 0x3d, 0xfa]'
2026-03-07T23:36:43.075374Z [info     ] crack.password_found           attempted=1 password='[0x9b, 0xb0, 0x3d, 0xfa]' source=dictionary
2026-03-07T23:36:43.075477Z [info     ] crack.dump_written             files=['/home/karl/Projects/sfp-eeprom-tool/bin-dumps/FTLX8571D3BCL-ARH01A2-unlocked-c189d46e6914f49d53ae17c936ee6f87a1dd10a3.bin']
2026-03-07T23:36:43.075522Z [info     ] crack.completed                attempted=1 source=dictionary
```

Neat :).

What did we get?

```shell
❯ ./sfp.py parse --input-file bin-dumps/FTLX8571D3BCL-ARH01A2-locked-59e297fe36f3dcaf6c726ada67bc2a53e68517a0.bin
source: bin-dumps/FTLX8571D3BCL-ARH01A2-locked-59e297fe36f3dcaf6c726ada67bc2a53e68517a0.bin
layout: per-module
base_address: 0x50
addresses: 0x50, 0x51
identifier: SFP/SFP+/SFP28 (0x03)
vendor: FINISAR CORP.
model: FTLX8571D3BCL
revision: A
serial: ARH01A2
date_code: 140421
cc_base: stored=0x48 calculated=0x48 valid=True
cc_ext: stored=0xb0 calculated=0xb0 valid=True
monitoring_type: 0x00
enhanced_options: 0x00
compliance: 0x00
```

And

```shell
❯ ./sfp.py parse --input-file bin-dumps/FTLX8571D3BCL-ARH01A2-unlocked-c189d46e6914f49d53ae17c936ee6f87a1dd10a3.bin
source: bin-dumps/FTLX8571D3BCL-ARH01A2-unlocked-c189d46e6914f49d53ae17c936ee6f87a1dd10a3.bin
layout: per-module
base_address: 0x50
addresses: 0x50, 0x51
identifier: SFP/SFP+/SFP28 (0x03)
vendor: FINISAR CORP.
model: FTLX8571D3BCL
revision: A
serial: ARH01A2
date_code: 140421
cc_base: stored=0x48 calculated=0x48 valid=True
cc_ext: stored=0xb0 calculated=0xb0 valid=True
monitoring_type: 0x00
enhanced_options: 0x00
compliance: 0x00
```

## Comparing the dumps

We now have a `locked` and `unlocked` dump as well as a dump from the SFP Wizard.
I do not know if the SFP Wizard dump is locked or unlocked, but we can compare the three dumps to see how they differ.

The files we have:

- `bin-dumps/FTLX8571D3BCL-ARH01A2-fromSFP.01.bin`
- `bin-dumps/FTLX8571D3BCL-ARH01A2-locked-59e297fe36f3dcaf6c726ada67bc2a53e68517a0.bin`
- `bin-dumps/FTLX8571D3BCL-ARH01A2-unlocked-c189d46e6914f49d53ae17c936ee6f87a1dd10a3.bin`

### Locked vs Unlocked

```shell
❯ diff -u <(xxd -g1 -c16 bin-dumps/FTLX8571D3BCL-ARH01A2-locked-59e297fe36f3dcaf6c726ada67bc2a53e68517a0.bin) <(xxd -g1 -c16 bin-dumps/FTLX8571D3BCL-ARH01A2-unlocked-c189d46e6914f49d53ae17c936ee6f87a1dd10a3.bin)
--- /proc/self/fd/14    2026-03-07 15:40:51.602217741 -0800
+++ /proc/self/fd/15    2026-03-07 15:40:51.603217723 -0800
@@ -20,13 +20,13 @@
 00000130: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
 00000140: 00 00 00 00 3f 80 00 00 00 00 00 00 01 00 00 00  ....?...........
 00000150: 01 00 00 00 01 00 00 00 01 00 00 00 00 00 00 1b  ................
-00000160: 21 36 7f d7 0f 19 15 c7 00 04 00 00 00 00 00 00  !6..............
-00000170: 00 40 00 00 00 40 00 00 ff ff ff ff ff ff ff 01  .@...@..........
-00000180: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
-00000190: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
-000001a0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
+00000160: 21 b8 7f d9 0f 18 15 b4 00 05 00 00 00 00 00 00  !...............
+00000170: 00 40 00 00 00 40 00 00 ff ff ff ff ff ff ff 00  .@...@..........
+00000180: 4e 00 f3 00 49 00 f8 00 90 88 71 48 8c a0 75 30  N...I.....qH..u0
+00000190: 19 c8 07 d0 18 9c 09 c4 27 10 09 d0 1f 07 0c 5a  ........'......Z
+000001a0: 27 10 00 64 1f 07 00 9e 00 00 00 00 00 00 00 00  '..d............
 000001b0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
-000001c0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
-000001d0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
-000001e0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
-000001f0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
+000001c0: 00 00 00 00 3f 80 00 00 00 00 00 00 01 00 00 00  ....?...........
+000001d0: 01 00 00 00 01 00 00 00 01 00 00 00 00 00 00 1b  ................
+000001e0: 21 ab 7f d9 0f 12 15 cc 00 05 00 00 00 00 00 00  !...............
+000001f0: 00 40 00 00 00 40 00 00 ff ff ff ff ff ff ff 00  .@...@..........
```

### SFP Wizard vs Locked

```shell
❯ diff -u <(xxd -g1 -c16 bin-dumps/FTLX8571D3BCL-ARH01A2-fromSFP.01.bin) <(xxd -g1 -c16 bin-dumps/FTLX8571D3BCL-ARH01A2-locked-59e297fe36f3dcaf6c726ada67bc2a53e68517a0.bin)
--- /proc/self/fd/14    2026-03-07 15:41:51.257125250 -0800
+++ /proc/self/fd/15    2026-03-07 15:41:51.258125232 -0800
@@ -20,8 +20,8 @@
 00000130: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
 00000140: 00 00 00 00 3f 80 00 00 00 00 00 00 01 00 00 00  ....?...........
 00000150: 01 00 00 00 01 00 00 00 01 00 00 00 00 00 00 1b  ................
-00000160: 23 f1 82 ca 00 98 00 00 00 01 00 00 00 00 b2 00  #...............
-00000170: 05 40 00 00 05 40 00 00 ff ff ff ff ff ff ff 01  .@...@..........
+00000160: 21 36 7f d7 0f 19 15 c7 00 04 00 00 00 00 00 00  !6..............
+00000170: 00 40 00 00 00 40 00 00 ff ff ff ff ff ff ff 01  .@...@..........
 00000180: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
 00000190: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
 000001a0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
```

### SFP Wizard vs Unlocked

```shell
❯ diff -u <(xxd -g1 -c16 bin-dumps/FTLX8571D3BCL-ARH01A2-fromSFP.01.bin) <(xxd -g1 -c16 bin-dumps/FTLX8571D3BCL-ARH01A2-unlocked-c189d46e6914f49d53ae17c936ee6f87a1dd10a3.bin)
--- /proc/self/fd/14    2026-03-07 15:43:47.490903381 -0800
+++ /proc/self/fd/15    2026-03-07 15:43:47.490903381 -0800
@@ -20,13 +20,13 @@
 00000130: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
 00000140: 00 00 00 00 3f 80 00 00 00 00 00 00 01 00 00 00  ....?...........
 00000150: 01 00 00 00 01 00 00 00 01 00 00 00 00 00 00 1b  ................
-00000160: 23 f1 82 ca 00 98 00 00 00 01 00 00 00 00 b2 00  #...............
-00000170: 05 40 00 00 05 40 00 00 ff ff ff ff ff ff ff 01  .@...@..........
-00000180: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
-00000190: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
-000001a0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
+00000160: 21 b8 7f d9 0f 18 15 b4 00 05 00 00 00 00 00 00  !...............
+00000170: 00 40 00 00 00 40 00 00 ff ff ff ff ff ff ff 00  .@...@..........
+00000180: 4e 00 f3 00 49 00 f8 00 90 88 71 48 8c a0 75 30  N...I.....qH..u0
+00000190: 19 c8 07 d0 18 9c 09 c4 27 10 09 d0 1f 07 0c 5a  ........'......Z
+000001a0: 27 10 00 64 1f 07 00 9e 00 00 00 00 00 00 00 00  '..d............
 000001b0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
-000001c0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
-000001d0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
-000001e0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
-000001f0: 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00  ................
+000001c0: 00 00 00 00 3f 80 00 00 00 00 00 00 01 00 00 00  ....?...........
+000001d0: 01 00 00 00 01 00 00 00 01 00 00 00 00 00 00 1b  ................
+000001e0: 21 ab 7f d9 0f 12 15 cc 00 05 00 00 00 00 00 00  !...............
+000001f0: 00 40 00 00 00 40 00 00 ff ff ff ff ff ff ff 00  .@...@..........
```

## Conclusion

Given that the delta between SFP Wizard and the `locked` dump is MUCH SMALLER than the delta between SFP Wizard and the `unlocked` dump, we can reasonably conclude that the SFP Wizard dump is `locked`.
This is more or less confirmed; when I try to read and then write to the _same module_ using the SFP Wizard, I get a "write failed" error which is consistent with the module being locked.
Additionally, `sfpw-tool fw passdb` does not show any passwords for this module and as shown above with the `crack` command, the password applied to this module is _not_ the same as what [Finisar claims it should be `0x00, 0x00, 0x00, 0x00`](docs/reference/Finisar_AN-2030.pdf).
