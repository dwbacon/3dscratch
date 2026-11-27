# Scratch Block Quick Reference

Quick reference for the most commonly used Scratch block opcodes when building your compiler.

## Motion Blocks

| Opcode | Description | Inputs |
|--------|-------------|---------|
| `motion_movesteps` | Move N steps | `STEPS` (number) |
| `motion_turnright` | Turn right N degrees | `DEGREES` (number) |
| `motion_turnleft` | Turn left N degrees | `DEGREES` (number) |
| `motion_goto` | Go to position | `TO` (menu: _random_, _mouse_, sprite) |
| `motion_gotoxy` | Go to x:y | `X` (number), `Y` (number) |
| `motion_glidesecstoxy` | Glide to x:y | `SECS` (number), `X` (number), `Y` (number) |
| `motion_pointindirection` | Point in direction | `DIRECTION` (number) |
| `motion_pointtowards` | Point towards | `TOWARDS` (menu) |
| `motion_changexby` | Change x by | `DX` (number) |
| `motion_setx` | Set x to | `X` (number) |
| `motion_changeyby` | Change y by | `DY` (number) |
| `motion_sety` | Set y to | `Y` (number) |
| `motion_ifonedgebounce` | If on edge, bounce | (none) |
| `motion_setrotationstyle` | Set rotation style | `STYLE` (field: menu) |
| `motion_xposition` | X position reporter | (none) |
| `motion_yposition` | Y position reporter | (none) |
| `motion_direction` | Direction reporter | (none) |

## Looks Blocks

| Opcode | Description | Inputs |
|--------|-------------|---------|
| `looks_sayforsecs` | Say for N seconds | `MESSAGE` (string), `SECS` (number) |
| `looks_say` | Say | `MESSAGE` (string) |
| `looks_thinkforsecs` | Think for N seconds | `MESSAGE` (string), `SECS` (number) |
| `looks_think` | Think | `MESSAGE` (string) |
| `looks_switchcostumeto` | Switch costume to | `COSTUME` (menu) |
| `looks_nextcostume` | Next costume | (none) |
| `looks_switchbackdropto` | Switch backdrop to | `BACKDROP` (menu) |
| `looks_changesizeby` | Change size by | `CHANGE` (number) |
| `looks_setsizeto` | Set size to | `SIZE` (number) |
| `looks_changeeffectby` | Change effect by | `EFFECT` (field), `CHANGE` (number) |
| `looks_seteffectto` | Set effect to | `EFFECT` (field), `VALUE` (number) |
| `looks_cleargraphiceffects` | Clear graphic effects | (none) |
| `looks_show` | Show | (none) |
| `looks_hide` | Hide | (none) |
| `looks_gotofrontback` | Go to front/back | `FRONT_BACK` (field: menu) |
| `looks_goforwardbackwardlayers` | Go forward/backward N layers | `FORWARD_BACKWARD` (field), `NUM` (number) |
| `looks_costumenumbername` | Costume number/name reporter | `NUMBER_NAME` (field) |
| `looks_backdropnumbername` | Backdrop number/name reporter | `NUMBER_NAME` (field) |
| `looks_size` | Size reporter | (none) |

## Sound Blocks

| Opcode | Description | Inputs |
|--------|-------------|---------|
| `sound_playuntildone` | Play sound until done | `SOUND_MENU` (menu) |
| `sound_play` | Start sound | `SOUND_MENU` (menu) |
| `sound_stopallsounds` | Stop all sounds | (none) |
| `sound_changeeffectby` | Change sound effect by | `EFFECT` (field), `VALUE` (number) |
| `sound_seteffectto` | Set sound effect to | `EFFECT` (field), `VALUE` (number) |
| `sound_cleareffects` | Clear sound effects | (none) |
| `sound_changevolumeby` | Change volume by | `VOLUME` (number) |
| `sound_setvolumeto` | Set volume to | `VOLUME` (number) |
| `sound_volume` | Volume reporter | (none) |

## Text to Speech Blocks (extension `text2speech`, online)

| Opcode | DSL | Inputs |
|--------|-----|--------|
| `text2speech_speakAndWait` | `speak_and_wait(text)` / `speak(text)` | `WORDS` (text, first 128 chars spoken) |
| `text2speech_setVoice` | `set_voice("alto")` | `VOICE` (menu `text2speech_menu_voices`: ALTO, TENOR, SQUEAK, GIANT, KITTEN) |
| `text2speech_setLanguage` | `set_language("en")` | `LANGUAGE` (menu `text2speech_menu_languages`: en, ja, es, fr, de, zh-cn, ...) |

## Event Blocks

| Opcode | Description | Inputs | Fields |
|--------|-------------|---------|--------|
| `event_whenflagclicked` | When green flag clicked | (none) | (none) |
| `event_whenkeypressed` | When key pressed | (none) | `KEY_OPTION` (field: menu) |
| `event_whenthisspriteclicked` | When this sprite clicked | (none) | (none) |
| `event_whenbackdropswitchesto` | When backdrop switches to | (none) | `BACKDROP` (field: menu) |
| `event_whengreaterthan` | When [timer/loudness] > N | `VALUE` (number) | `WHENGREATERTHANMENU` (field) |
| `event_whenbroadcastreceived` | When I receive | (none) | `BROADCAST_OPTION` (field: menu) |
| `event_broadcast` | Broadcast | `BROADCAST_INPUT` (menu/string) | (none) |
| `event_broadcastandwait` | Broadcast and wait | `BROADCAST_INPUT` (menu/string) | (none) |

## Control Blocks

| Opcode | Description | Inputs |
|--------|-------------|---------|
| `control_wait` | Wait N seconds | `DURATION` (number) |
| `control_repeat` | Repeat N times | `TIMES` (number), `SUBSTACK` (blocks) |
| `control_forever` | Forever | `SUBSTACK` (blocks) |
| `control_if` | If condition | `CONDITION` (boolean), `SUBSTACK` (blocks) |
| `control_if_else` | If-else | `CONDITION` (boolean), `SUBSTACK` (blocks), `SUBSTACK2` (blocks) |
| `control_wait_until` | Wait until | `CONDITION` (boolean) |
| `control_repeat_until` | Repeat until | `CONDITION` (boolean), `SUBSTACK` (blocks) |
| `control_stop` | Stop | (none), `STOP_OPTION` (field: "all", "this script", "other scripts") |
| `control_start_as_clone` | When I start as a clone | (none) |
| `control_create_clone_of` | Create clone of | `CLONE_OPTION` (menu) |
| `control_delete_this_clone` | Delete this clone | (none) |

## Sensing Blocks

| Opcode | Description | Inputs |
|--------|-------------|---------|
| `sensing_touchingobject` | Touching? | `TOUCHINGOBJECTMENU` (menu) |
| `sensing_touchingcolor` | Touching color? | `COLOR` (color) |
| `sensing_coloristouchingcolor` | Color touching color? | `COLOR` (color), `COLOR2` (color) |
| `sensing_distanceto` | Distance to | `DISTANCETOMENU` (menu) |
| `sensing_askandwait` | Ask and wait | `QUESTION` (string) |
| `sensing_answer` | Answer reporter | (none) |
| `sensing_keypressed` | Key pressed? | `KEY_OPTION` (menu) |
| `sensing_mousedown` | Mouse down? | (none) |
| `sensing_mousex` | Mouse x reporter | (none) |
| `sensing_mousey` | Mouse y reporter | (none) |
| `sensing_setdragmode` | Set drag mode | `DRAG_MODE` (field: "draggable", "not draggable") |
| `sensing_loudness` | Loudness reporter | (none) |
| `sensing_timer` | Timer reporter | (none) |
| `sensing_resettimer` | Reset timer | (none) |
| `sensing_of` | [property] of [object] | `PROPERTY` (field), `OBJECT` (menu) |
| `sensing_current` | Current [time unit] | `CURRENTMENU` (field: "year", "month", "date", "day of week", "hour", "minute", "second") |
| `sensing_dayssince2000` | Days since 2000 | (none) |
| `sensing_username` | Username | (none) |

## Operator Blocks

| Opcode | Description | Inputs |
|--------|-------------|---------|
| `operator_add` | Addition | `NUM1` (number), `NUM2` (number) |
| `operator_subtract` | Subtraction | `NUM1` (number), `NUM2` (number) |
| `operator_multiply` | Multiplication | `NUM1` (number), `NUM2` (number) |
| `operator_divide` | Division | `NUM1` (number), `NUM2` (number) |
| `operator_random` | Random | `FROM` (number), `TO` (number) |
| `operator_gt` | Greater than | `OPERAND1` (any), `OPERAND2` (any) |
| `operator_lt` | Less than | `OPERAND1` (any), `OPERAND2` (any) |
| `operator_equals` | Equals | `OPERAND1` (any), `OPERAND2` (any) |
| `operator_and` | Logical AND | `OPERAND1` (boolean), `OPERAND2` (boolean) |
| `operator_or` | Logical OR | `OPERAND1` (boolean), `OPERAND2` (boolean) |
| `operator_not` | Logical NOT | `OPERAND` (boolean) |
| `operator_join` | Join strings | `STRING1` (string), `STRING2` (string) |
| `operator_letter_of` | Letter N of string | `LETTER` (number), `STRING` (string) |
| `operator_length` | Length of string | `STRING` (string) |
| `operator_contains` | String contains? | `STRING1` (string), `STRING2` (string) |
| `operator_mod` | Modulo | `NUM1` (number), `NUM2` (number) |
| `operator_round` | Round | `NUM` (number) |
| `operator_mathop` | Math operation | `NUM` (number), `OPERATOR` (field: "abs", "floor", "ceiling", "sqrt", "sin", "cos", "tan", "asin", "acos", "atan", "ln", "log", "e ^", "10 ^") |

## Data (Variables & Lists) Blocks

| Opcode | Description | Inputs | Fields |
|--------|-------------|---------|--------|
| `data_variable` | Variable reporter | (none) | `VARIABLE` (field: [name, id]) |
| `data_setvariableto` | Set variable to | `VALUE` (any) | `VARIABLE` (field) |
| `data_changevariableby` | Change variable by | `VALUE` (number) | `VARIABLE` (field) |
| `data_showvariable` | Show variable | (none) | `VARIABLE` (field) |
| `data_hidevariable` | Hide variable | (none) | `VARIABLE` (field) |
| `data_listcontents` | List reporter | (none) | `LIST` (field: [name, id]) |
| `data_addtolist` | Add to list | `ITEM` (any) | `LIST` (field) |
| `data_deleteoflist` | Delete item from list | `INDEX` (number) | `LIST` (field) |
| `data_deletealloflist` | Delete all of list | (none) | `LIST` (field) |
| `data_insertatlist` | Insert at index | `ITEM` (any), `INDEX` (number) | `LIST` (field) |
| `data_replaceitemoflist` | Replace item in list | `INDEX` (number), `ITEM` (any) | `LIST` (field) |
| `data_itemoflist` | Item N of list | `INDEX` (number) | `LIST` (field) |
| `data_itemnumoflist` | Item # of item in list | `ITEM` (any) | `LIST` (field) |
| `data_lengthoflist` | Length of list | (none) | `LIST` (field) |
| `data_listcontainsitem` | List contains item? | `ITEM` (any) | `LIST` (field) |
| `data_showlist` | Show list | (none) | `LIST` (field) |
| `data_hidelist` | Hide list | (none) | `LIST` (field) |

## Procedures (Custom Blocks) Blocks

| Opcode | Description | Inputs |
|--------|-------------|---------|
| `procedures_definition` | Define custom block | `custom_block` (mutation: prototype block) |
| `procedures_call` | Call custom block | (inputs defined by mutation) |
| `procedures_prototype` | Prototype (part of definition) | (mutation defines arguments) |
| `argument_reporter_string_number` | String/number argument reporter | `VALUE` (field: argument name) |
| `argument_reporter_boolean` | Boolean argument reporter | `VALUE` (field: argument name) |

## Input/Shadow Types

When creating block inputs, use these type codes:

| Code | Constant | Description | Example |
|------|----------|-------------|---------|
| 1 | INPUT_SAME_BLOCK_SHADOW | Unobscured shadow | `[1, [4, "10"]]` |
| 2 | INPUT_BLOCK_NO_SHADOW | No shadow, just block | `[2, "blockId"]` |
| 3 | INPUT_DIFF_BLOCK_SHADOW | Obscured shadow | `[3, "blockId", [4, "10"]]` |

## Primitive Types

| Code | Constant | Description | Format |
|------|----------|-------------|---------|
| 4 | MATH_NUM_PRIMITIVE | Number | `[4, "10"]` |
| 5 | POSITIVE_NUM_PRIMITIVE | Positive number | `[5, "10"]` |
| 6 | WHOLE_NUM_PRIMITIVE | Whole number | `[6, "10"]` |
| 7 | INTEGER_NUM_PRIMITIVE | Integer | `[7, "10"]` |
| 8 | ANGLE_NUM_PRIMITIVE | Angle | `[8, "90"]` |
| 9 | COLOR_PICKER_PRIMITIVE | Color | `[9, "#ff0000"]` |
| 10 | TEXT_PRIMITIVE | Text/String | `[10, "hello"]` |
| 11 | BROADCAST_PRIMITIVE | Broadcast message | `[11, "message", "msgId"]` |
| 12 | VAR_PRIMITIVE | Variable | `[12, "varName", "varId"]` |
| 13 | LIST_PRIMITIVE | List | `[13, "listName", "listId"]` |

## Block Structure Template

```json
{
  "blockId": {
    "opcode": "operator_add",
    "next": "nextBlockId",
    "parent": "parentBlockId",
    "inputs": {
      "NUM1": [1, [4, "10"]],
      "NUM2": [2, "anotherBlockId"]
    },
    "fields": {
      "VARIABLE": ["varName", "varId"]
    },
    "shadow": false,
    "topLevel": false,
    "x": 0,
    "y": 0
  }
}
```

## Python to Scratch Mapping Cheat Sheet

| Python | Scratch Opcode | Notes |
|--------|----------------|-------|
| `x + y` | `operator_add` | |
| `x - y` | `operator_subtract` | |
| `x * y` | `operator_multiply` | |
| `x / y` | `operator_divide` | |
| `x % y` | `operator_mod` | |
| `x == y` | `operator_equals` | |
| `x > y` | `operator_gt` | |
| `x < y` | `operator_lt` | |
| `x and y` | `operator_and` | |
| `x or y` | `operator_or` | |
| `not x` | `operator_not` | |
| `str1 + str2` | `operator_join` | String concatenation |
| `len(str)` | `operator_length` | |
| `round(x)` | `operator_round` | |
| `random.randint(a, b)` | `operator_random` | |
| `print(x)` | `looks_say` | Or `looks_sayforsecs` |
| `x = value` | `data_setvariableto` | |
| `x += value` | `data_changevariableby` | |
| `for i in range(n):` | `control_repeat` | |
| `while True:` | `control_forever` | |
| `while cond:` | `control_repeat_until` | Use `not cond` |
| `if cond:` | `control_if` | |
| `if cond: ... else:` | `control_if_else` | |
| `time.sleep(n)` | `control_wait` | |
| `input(prompt)` | `sensing_askandwait` + `sensing_answer` | |

## Tips

1. **Every script needs a hat block** (like `event_whenflagclicked`) at the top
2. **Link blocks with `next`**: Set `blockA.next = "blockB_id"` to connect them
3. **Set parent for nested blocks**: Blocks inside loops/ifs need `parent` set
4. **Use INPUT_BLOCK_NO_SHADOW (2)** when connecting blocks together
5. **Use INPUT_SAME_BLOCK_SHADOW (1)** for simple values (numbers, strings)
6. **Generate unique IDs** for every block and variable

## See Also

- Full implementation: `scratch-vm/src/blocks/`
- Serialization code: `scratch-vm/src/serialization/sb3.js`
- Your compiler: `compiler/sb3_compiler.py`
