; Proportional English text for Monster Complete World (SLPS-01870). RE notes: docs/re/text.md.
;
; Every line goes through text_open (0x80023BDC): it rasterises one 16x16 cell per character and the draw loop
; (0x80026FE0) puts the cells side by side, 13 px apart. The hook writes the whole line into a 1bpp bitmap first and
; cuts that into 13 px cells, so letters have their own widths and the game's cells, colours, outline and typewriter
; still work. Text is ASCII (1 byte) or Shift-JIS (2 bytes); both may be mixed.
;
; tools/insert.py defines (-strequ/-equ): EXE_IN, EXE_OUT, FREE; it writes the tables included at the end.
.psx
.open EXE_IN, EXE_OUT, 0x8000F800

RASTER      equ 0x8002421C  ; (22-byte glyph, 4bpp cell, style)
SJIS_GLYPH  equ 0x80028ED0  ; (2-byte text, 0) -> glyph, or a small number for a control character
DRAWSYNC    equ 0x800ED4F8
LOADIMAGE   equ 0x800ED7A4  ; (rect, pixels)
SPRITE      equ 0x8006E7AC  ; (x, y, w, h, u, v, clut x, clut y, ...)
SORTSPRITE  equ 0x800F210C
OTAG        equ 0x8016A344
OT_INDEX    equ 0x8014ED44  ; s16, which of the two ordering tables is being built
RECORDS     equ 0x80169544  ; 6 bytes per cell: s16 column, s16 row, u8 colour; 96 bytes per slot
SLOTS       equ 0x801EB684  ; 248 bytes per slot; +3 = cells in use
SMALL_SYMS  equ 0x8001BD90  ; 13 u16: the full-width characters behind tiles (72 + 8i, 248)
TEXT_BUFFER equ 0x801EE7F0  ; where screens put a line together before text_open
MAP_NAME    equ 0x8016AA70
CELL        equ 13
LINE_BYTES  equ 40
LINE_MAX    equ 272         ; last pen position that still draws

; ---------------------------------------------------------------- hooks
.org 0x80023CAC             ; no copy of the text into the slot (225 bytes there, longer text ran into the next slot)
    nop
    nop
.org 0x80023D4C
    j   vwf_open
    andi s2,s2,0xFF

.org 0x800272C4             ; draw loop: a cell's picture starts 2 px in, so the outline of the cell before it is there
    andi v0,a1,0xF
    sll  v0,v0,4
    ori  v0,v0,2
    sb   v0,0x2E(sp)
    lui  at,0x801F
    addu at,at,s0
    lbu  v0,-0x4977(at)
    andi a1,a1,0xF0

.org 0x800E8E5C             ; 8x8 font
    j   small_text
    nop

.org 0x800E8BF8             ; message box sized from its text
    jal  box_measure
    nop
    j    0x800E8CEC         ; a3 = widest line in px, t0 = lines
    nop

.org 0x800E92FC             ; numbers: pad with a space as wide as a digit (0x81AD)
    ori  v0,zero,0xAD
.org 0x800E9564
    ori  v0,zero,0xAD

.org 0x80080B98             ; two strlens written out in place: a centred title ...
    lui  a0,hi(TEXT_BUFFER)
    jal  vlen
    addiu a0,a0,lo(TEXT_BUFFER)
    b    0x80080BCC
    nop
    .fill 0x80080BCC - 0x80080BAC, 0    ; the old loop's dead tail: it branched back into the lines above
.org 0x800C1D64             ; ... and the box around a dungeon's name
    lui  a0,hi(MAP_NAME)
    jal  vlen
    addiu a0,a0,lo(MAP_NAME)
    b    0x800C1D90
    move t0,v0

.org 0x80070438             ; strlen of TEXT_BUFFER, 38 callers that centre a text or size its box
    j    buf_len
    nop
; ... and the same loop written out in 22 more places (names in the middle of a box), in two shapes
.macro inline_len,head,reg,exit
.org head
    jal  buf_len
    nop
    b    exit
    move reg,v0
.endmacro
.macro inline_len_shifted,head
.org head
    jal  buf_len
    nop
    move s0,v0
    b    head + 15 * 4
    sll  v0,s0,16
.endmacro
    inline_len 0x8007A09C,s0,0x8007A0D0
    inline_len 0x8007A288,s0,0x8007A2BC
    inline_len 0x800826D8,s0,0x8008270C
    inline_len 0x80086B44,s0,0x80086B78
    inline_len 0x8009C038,s1,0x8009C06C
    inline_len 0x8009C1C4,s1,0x8009C1F8
    inline_len 0x8009E488,s1,0x8009E4BC
    inline_len 0x8009E3A0,s1,0x8009E4BC
    inline_len 0x8009FD80,s1,0x8009FDB4
    inline_len 0x8009FEF8,s1,0x8009FF2C
    inline_len 0x800A4FC4,s1,0x800A4FF8
    inline_len 0x800A515C,s1,0x800A5190
    inline_len 0x800A5FBC,s1,0x800A5FF0
    inline_len 0x800A5ED8,s1,0x800A5FF0
    inline_len_shifted 0x8008258C
    inline_len_shifted 0x80086D40
    inline_len_shifted 0x8008F998
    inline_len_shifted 0x8008FAD0
    inline_len_shifted 0x800A67FC
    inline_len_shifted 0x800A6984
    inline_len_shifted 0x800A7B04
    inline_len_shifted 0x800A7FD8

.org 0x8007D77C             ; calendar, "Advance to 3/5?": the box started at the text and was always 246 px wide
    negu a3,a1
.org 0x8007D7AC
    sll  a3,a3,1
.org 0x8007D7B8
    nop
.org 0x80097F5C             ; a cup's date: numbers without padding, text in the middle of its box
    jal  date_num
.org 0x80097F78
    jal  date_num
.org 0x80097FC4
    addiu a3,zero,-33
.org 0x80018BDC             ; the hero screen's "SEISEKI@" header (romaji for results; '@' ends it)
    .asciiz "RECORD@"

.org 0x800CA7D8             ; the hero's birthday "1/1": the day without padding
    jal  date_num

.org 0x800213EC             ; naming the hero: "Karasumaru" is longer than the editor's 8 letters, so it opens empty
    jal  hero_field         ; was: strcpy. An empty entry still gets the default name

.org 0x80021600             ; naming the team: opens empty for the same reason as the monster's name below
    la   a1,blank_name      ; was: the suggested team's name, which an empty entry still gets
.org 0x80021614
    nop

.org 0x80047E50             ; naming a new monster: the editor holds 2-byte letters, so don't put the species' ASCII
    nop                     ; name into it. It opens empty, and the game gives an empty entry the species' name

.org 0x80028BBC             ; name entry: the typed name sits over one underscore per letter (0x80 = fixed pitch)
    ori  v0,zero,0x80 | CELL

.org 0x8007EFD0             ; random dungeon names: two parts out of one list, each with a capital ("TonKazuki")
    jal  join_name
.org 0x80085620
    jal  join_name

.org 0x80069E88             ; battle: a skill's name in its banner, centred to the pixel (it was to the cell)
    jal  half_px
    nop
    b    0x80069EB4
    move a3,v0
.org 0x80093B30             ; the arena's round titles, in three copies: last picture 0xA0 after 0x80, 0x60 after 0x40
    addiu v0,v0,0x20
.org 0x800992E8
    addiu v0,v0,0x20
.org 0x8009A30C
    addiu v0,v0,0x20
.org 0x80093BE4
    jal  round_title
.org 0x80093C78
    jal  round_title
.org 0x80093D08
    jal  round_title
.org 0x80093D94
    jal  round_title
.org 0x80093E24
    jal  round_title
.org 0x80093EB0
    jal  round_title
.org 0x8009939C
    jal  round_title
.org 0x80099430
    jal  round_title
.org 0x800994BC
    jal  round_title
.org 0x8009954C
    jal  round_title
.org 0x800995D8
    jal  round_title
.org 0x80099668
    jal  round_title
.org 0x8009A3BC
    jal  round_title
.org 0x8009A454
    jal  round_title
.org 0x8009A4E4
    jal  round_title
.org 0x8009A574
    jal  round_title
.org 0x8009A604
    jal  round_title
.org 0x8009A694
    jal  round_title
.org 0x800213A0             ; a new game's questions, centred: "Enter the hero's name", 113 px (its box starts later)
    addiu a3,zero,-33
.org 0x800216A0             ; "Enter your team's name", 121 px
    addiu a3,zero,-64
.org 0x80021938             ; "Enter your birth month", 118 px
    addiu a3,zero,-62
.org 0x80021CA4             ; "Enter your birth day", 105 px
    addiu a3,zero,-55
.org 0x80022130             ; "Enter your blood type", 113 px
    addiu a3,zero,-59
.org 0x8002E2AC             ; the two teams' names in the bar under a battle
    jal  team_name
.org 0x8002E3B4
    jal  team_name
.org 0x800700B0             ; the stat bar under the party lists
    jal  stat_row_1
.org 0x80070170
    jal  stat_row_2

.org 0x80072AC8             ; calendar: its month was one or two digit pictures and 月; now the month's name
    nop
.org 0x80072BDC
    nop
.org 0x80072C44
    jal  month_name
.org 0x80072C80             ; and its box: 64 px wide, 40 before
    addiu a1,zero,-30
.org 0x80072C8C
    ori  a3,zero,64

.org 0x800B5BA0             ; town: the day was one kanji tile and a picture of "ようび"; now three small letters
    addiu a3,s0,-0x1C
    jal  draw_weekday
    lbu  a0,0(a2)
    b    0x800B5C00
    nop

.org 0x800CC838             ; album: the zeros before a number under 100 (the digits are 6 px apart now) ...
    addiu a1,a1,0x21
.org 0x800CC89C             ; ... or under 10
    addiu a1,a1,0x21
.org 0x800CCD88             ; album: the facts start 10 px further right, to clear "Element: Water" ...
    addiu a3,a3,0x56
.org 0x800CCE88             ; ... which starts 3 px further left
    addiu a3,a3,3

; ---------------------------------------------------------------- code and data in the freed kanji font
.org FREE

; hero_field(a0 = the editor's text, a1 = default name): strcpy, but blanks for a name in ASCII (the editor holds 2-byte
; letters)
hero_field:
    lbu  t0,0(a1)
    nop
    sltiu t0,t0,0x80
    beqz t0,@@copy
    nop
    la   a1,blank_name
@@copy:
    j    0x800EB1AC         ; strcpy
    nop

; draw_weekday(a0 = day, 0 = Sunday, a3 = sprite placed at the left of the date's box)
draw_weekday:
    ori  v0,zero,8
    sh   v0,8(a3)           ; the tile's size: 12x12 before
    sh   v0,0xA(a3)
    lh   a1,4(a3)
    lh   a2,6(a3)
    addiu a1,a1,12          ; 18 px of letters in the box's 42
    addiu a2,a2,2
    la   t0,weekday_names
    sll  t1,a0,2
    j    small_text
    addu a0,t0,t1
weekday_names:
    .ascii "SUN",0,"MON",0,"TUE",0,"WED",0,"THU",0,"FRI",0,"SAT",0
.align 4

; month_name: text_open for the calendar's heading, with the name of the month on show
month_name:
    lh   t0,0x3CC(gp)       ; 0 = January
    la   t1,month_names
    sll  t0,t0,3
    addu t0,t0,t1
    lw   a1,0(t0)
    j    0x80023BDC
    lw   a3,4(t0)
month_names:                ; name, x that centres it on the box
    .word @@m1,-18, @@m2,-21, @@m3,-13, @@m4,-9, @@m5,-8, @@m6,-10
    .word @@m7,-8, @@m8,-15, @@m9,-25, @@m10,-17, @@m11,-22, @@m12,-22
@@m1: .asciiz "January"
@@m2: .asciiz "February"
@@m3: .asciiz "March"
@@m4: .asciiz "April"
@@m5: .asciiz "May"
@@m6: .asciiz "June"
@@m7: .asciiz "July"
@@m8: .asciiz "August"
@@m9: .asciiz "September"
@@m10: .asciiz "October"
@@m11: .asciiz "November"
@@m12: .asciiz "December"
.align 4

; join_name(a0 = first part, a1 = second part): strcat, with the second part's first letter made small
join_name:
    move t0,a0
@@end:
    lbu  t1,0(t0)
    nop
    bnez t1,@@end
    addiu t0,t0,1
    lbu  t1,0(a1)
    addiu a1,a1,1
    ori  t1,t1,0x20
    sb   t1,-1(t0)          ; t0 is one past the old end
    j    0x800EB08C         ; strcat
    sb   zero,0(t0)

; text = pointer behind a 0x0E byte -> the name it stands for; ref_ret = where the text goes on
; Some windows print memory that holds no text (a card's DATA window for trade data): a 0x0E there must not send us off.
.macro enter_ref,text
    lbu  t0,0(text)
    lbu  t1,1(text)
    addiu t0,t0,-0x80
    bltz t0,@@no_ref
    addiu t1,t1,-0x80
    bltz t1,@@no_ref
    sll  t2,t1,7
    subu t2,t2,t1
    addu t0,t0,t2
    la   t2,ref_table
    lw   t2,4(t2)
    nop
    sltu t2,t0,t2
    beqz t2,@@no_ref
    sll  t0,t0,2
    addiu text,text,2
    la   t2,ref_ret
    sw   text,0(t2)
    la   t2,ref_table
    lw   t2,0(t2)
    nop
    addu t2,t2,t0
    lw   text,0(t2)
@@no_ref:
.endmacro

; decode(s1 = text) -> v0 = kind, v1 = value; s1 moves on. Kinds: 0 end, 1 English glyph (v1 = width byte + 11 rows),
; 2 Japanese glyph (v1 = 22 bytes), 3 newline, 4 colour (v1), 5 advance (v1 px), 6 full-width space (v1 px
; more in front of a number).
; 0x0E lo hi stands for text (lo - 0x80) + (hi - 0x80) * 127 of ref_table: what is longer than its field lives there.
; Always read a text to its end: ref_ret holds the way back out of such a name.
decode:
    lbu  t0,0(s1)
    nop
    beqz t0,@@end
    sltiu t1,t0,0x80
    beqz t1,@@wide
    addiu s1,s1,1
    ori  t1,zero,0x0E
    beq  t0,t1,@@ref
    ori  t1,zero,0x0A
    beq  t0,t1,@@newline
    addiu t1,t0,-0x20
    bltz t1,@@advance
    move v1,t0
@@ascii:                    ; t1 = character - 0x20
    sll  t2,t1,1
    addu t2,t2,t1
    sll  t2,t2,2
    la   v1,font_en
    addu v1,v1,t2
    jr   ra
    ori  v0,zero,1
@@ref:
    enter_ref s1
    b    decode
    nop
@@end:
    la   t2,ref_ret
    lw   t1,0(t2)
    nop
    beqz t1,@@really
    nop
    sw   zero,0(t2)
    b    decode
    move s1,t1
@@really:
    jr   ra
    move v0,zero
@@advance:
    jr   ra
    ori  v0,zero,5
@@newline:
    jr   ra
    ori  v0,zero,3
@@space:                    ; v1 = px that the digits of a number right behind it are narrower than their cells
    move v1,zero
    move t3,s1
    lbu  t1,0(t3)
    lbu  t2,1(t3)
    sll  t1,t1,8
    or   t1,t1,t2
    ori  t2,zero,0x817B     ; a full-width plus may come first
    bne  t1,t2,@@digit
    nop
    addiu t3,t3,2
@@digits:
    lbu  t1,0(t3)
    lbu  t2,1(t3)
    sll  t1,t1,8
    or   t1,t1,t2
@@digit:
    ori  t2,zero,0x81AD     ; the padding inside a number
    beq  t1,t2,@@narrow
    ori  t2,zero,0x824F
    subu t1,t1,t2
    sltiu t1,t1,10
    beqz t1,@@spaced
    nop
@@narrow:
    addiu t3,t3,2
    b    @@digits
    addiu v1,v1,CELL - 6
@@spaced:
    jr   ra
    ori  v0,zero,6
@@figure:
    ori  v1,zero,6
    jr   ra
    ori  v0,zero,5
@@wide:
    lbu  t1,0(s1)
    sll  t0,t0,8
    beqz t1,@@end           ; cut in half
    or   t0,t0,t1
    addiu s1,s1,1
    ori  t1,zero,0x8140
    beq  t0,t1,@@space
    ori  t1,zero,0x81AD
    beq  t0,t1,@@figure
    ori  t1,zero,0x818F
    beq  t0,t1,@@yen
    ori  t1,zero,0x8197
    beq  t0,t1,@@at
    ori  t2,zero,0x824F
    subu t1,t0,t2
    sltiu t2,t1,10
    bnez t2,@@ascii         ; full-width digits
    addiu t1,t1,0x10
    ori  t2,zero,0x8260
    subu t1,t0,t2
    sltiu t2,t1,26
    bnez t2,@@ascii         ; A-Z
    addiu t1,t1,0x21
    ori  t2,zero,0x8281
    subu t1,t0,t2
    sltiu t2,t1,26
    bnez t2,@@ascii         ; a-z
    addiu t1,t1,0x41
    ori  t1,zero,0x889F
    sltu t1,t0,t1
    bnez t1,@@glyph
    nop
    ori  t0,zero,0x81AC     ; kanji: this code sits on their font; draw the "missing glyph" bar
@@glyph:
    addiu sp,sp,-0x20
    sw   ra,0x1C(sp)
    srl  t1,t0,8
    sb   t1,0x10(sp)
    sb   t0,0x11(sp)
    addiu a0,sp,0x10
    jal  SJIS_GLYPH
    move a1,zero
    lw   ra,0x1C(sp)
    addiu sp,sp,0x20
    sltiu t0,v0,0x20        ; a control code of the original: leave a gap
    move v1,v0
    beqz t0,@@glyph_ok
    ori  v0,zero,2
    ori  v1,zero,CELL
    ori  v0,zero,5
@@glyph_ok:
    jr   ra
    nop
@@yen:                      ; yen + full-width n = newline
    lbu  t1,0(s1)
    lbu  t2,1(s1)
    sll  t1,t1,8
    or   t1,t1,t2
    ori  t2,zero,0x828E
    bne  t1,t2,@@glyph
    nop
    addiu s1,s1,2
    jr   ra
    ori  v0,zero,3
@@at:                       ; full-width @ + 0-9 a-f = colour; the original draws 1 with palette 5
    lbu  t1,0(s1)
    lbu  t2,1(s1)
    sll  t1,t1,8
    or   t1,t1,t2
    ori  t2,zero,0x824F
    subu v1,t1,t2
    sltiu t2,v1,10
    bnez t2,@@at_ok
    ori  t2,zero,0x8281
    subu v1,t1,t2
    sltiu t2,v1,6
    beqz t2,@@glyph
    addiu v1,v1,10
@@at_ok:
    addiu s1,s1,2
    ori  t2,zero,1
    bne  v1,t2,@@at_done
    nop
    ori  v1,zero,5
@@at_done:
    jr   ra
    ori  v0,zero,4

; ---- text_open from 0x80023D4C on: s0 = slot * 248, s1 = text, s2 = slot, s6 = column pitch; frame of text_open.
; s3 = pen (px), s4 = where this colour run starts, s5 = cells made, s7 = row, fp = colour
vwf_open:
    la   t1,SLOTS           ; s6 = 0: proportional. The shop's 12 px lists become so too
    addu t1,t1,s0
    andi t0,s6,0x80
    bnez t0,@@pitch         ; the typed name: one character per cell, 13 px apart
    sltiu t2,s6,20
    beqz t2,@@wide_pitch    ; the name keyboard: one character per cell, at its own pitch
    nop
    move s6,zero
@@pitch:
    ori  t0,zero,CELL
    sb   t0,0x14(t1)
@@wide_pitch:
    la   t0,SLOTS + 0x18    ; the first 223 bytes of the text stay in the slot, for tools/debug/textlog.lua
    addu t0,t0,s0
    addiu t1,t0,223
    move t2,s1
@@log:
    lbu  t3,0(t2)
    addiu t2,t2,1
    sb   t3,0(t0)
    beqz t3,@@logged
    addiu t0,t0,1
    bne  t0,t1,@@log
    nop
    sb   zero,0(t0)
@@logged:
    move s3,zero
    move s4,zero
    move s5,zero
    move s7,zero
    jal  clear_line
    move fp,zero
@@next:
    jal  decode
    nop
    beqz v0,@@end
    ori  t0,zero,1
    beq  v0,t0,@@english
    ori  t0,zero,2
    beq  v0,t0,@@japanese
    ori  t0,zero,3
    beq  v0,t0,@@newline
    ori  t0,zero,4
    beq  v0,t0,@@colour
    ori  t0,zero,6
    beq  v0,t0,@@space
    nop
    b    @@step
    move a1,v1
@@english:
    lbu  a1,0(v1)
    addiu a0,v1,1
    ori  a2,zero,1
    beqz s6,@@draw
    move a3,zero
    ori  a3,zero,CELL - 1   ; fixed pitch: in the middle of the cell
    subu a3,a3,a1
    srl  a3,a3,1
@@draw:
    addu s3,s3,a3
    jal  draw               ; keeps a1 and a3
    addiu a1,a1,1
    b    @@step
    subu s3,s3,a3
@@japanese:
    move a0,v1
    ori  a2,zero,2
    jal  draw
    ori  a1,zero,CELL
    b    @@step
    nop
@@space:
    ori  a1,zero,CELL
    bnez s6,@@step
    nop
    jal  snap
    move a1,s3
    b    @@next
    move s3,a1
@@step:                     ; a1 = advance
    beqz s6,@@proportional
    nop
    ori  a1,zero,CELL
@@proportional:
    b    @@next
    addu s3,s3,a1
@@newline:
    jal  flush
    nop
    jal  clear_line
    addiu s7,s7,1
    move s3,zero
    b    @@next
    move s4,zero
@@colour:
    jal  flush
    sw   v1,0x2020(sp)
    jal  clear_line
    move s4,s3
    lw   fp,0x2020(sp)
    b    @@next
    nop
@@end:
    jal  flush
    nop
    j    0x80024158
    nop

; snap(a1 = pen, v1) -> a1: a full-width space ends on the 13 px grid, so names padded with them still line up; v1 px
; more before a number, so columns of numbers end where the Japanese ones do
snap:
    addiu a1,a1,CELL - 1
    ori  t0,zero,CELL
    divu a1,t0
    mflo t0
    addiu t0,t0,1
    sll  a1,t0,1
    addu a1,a1,t0
    sll  a1,a1,2
    addu a1,a1,t0
    jr   ra
    addu a1,a1,v1

clear_line:
    la   t0,line
    addiu t1,t0,LINE_BYTES * 11
@@loop:
    sw   zero,0(t0)
    addiu t0,t0,4
    bne  t0,t1,@@loop
    nop
    jr   ra
    nop

; draw(a0 = rows, a2 = bytes per row) at pen s3; keeps a1
draw:
    sltiu t0,s3,LINE_MAX + 1
    beqz t0,@@out
    addiu t0,s3,8
    srl  t1,t0,3
    andi t0,t0,7
    la   t2,line
    addu t2,t2,t1
    ori  t3,zero,11
@@row:
    lbu  t4,0(a0)
    lbu  t5,1(a0)
    sll  t4,t4,16
    sltiu t6,a2,2
    bnez t6,@@one
    nop
    sll  t5,t5,8
    or   t4,t4,t5
@@one:
    srlv t4,t4,t0
    srl  t6,t4,16
    lbu  t7,0(t2)
    lbu  t8,1(t2)
    or   t7,t7,t6
    sb   t7,0(t2)
    srl  t6,t4,8
    or   t8,t8,t6
    sb   t8,1(t2)
    lbu  t7,2(t2)
    addu a0,a0,a2
    or   t7,t7,t4
    sb   t7,2(t2)
    addiu t3,t3,-1
    bnez t3,@@row
    addiu t2,t2,LINE_BYTES
@@out:
    jr   ra
    nop

; flush: the bitmap between s4 and s3 becomes cells
flush:
    beq  s3,s4,@@out
    ori  t0,zero,CELL
    sw   ra,0x2030(sp)
    divu s4,t0
    mflo t1
    sw   t1,0x2038(sp)      ; column
    addiu t2,s3,1
    ori  t0,zero,CELL
    divu t2,t0
    mflo t1
    sltiu t0,t1,LINE_MAX / CELL + 2
    bnez t0,@@last_ok       ; text past LINE_MAX was not drawn, the bitmap ends there
    nop
    ori  t1,zero,LINE_MAX / CELL + 1
@@last_ok:
    sw   t1,0x2040(sp)      ; last column
@@cell:
    lw   t0,0x2038(sp)
    lw   t1,0x2040(sp)
    sll  t2,t0,1
    slt  t1,t1,t0
    bnez t1,@@done
    addu t2,t2,t0
    sll  t2,t2,2
    addu t2,t2,t0
    addiu t2,t2,6           ; 8 px margin - 2
    andi t3,t2,7
    srl  t2,t2,3
    la   t4,line
    addu t2,t2,t4
    la   t4,cell_rows
    ori  t5,zero,11
    move t6,zero
@@row:
    lbu  t7,0(t2)
    lbu  t8,1(t2)
    lbu  t9,2(t2)
    sll  t7,t7,16
    sll  t8,t8,8
    or   t7,t7,t8
    or   t7,t7,t9
    sllv t7,t7,t3
    srl  t7,t7,8
    andi t7,t7,0xFFFF
    or   t6,t6,t7
    srl  t8,t7,8
    sb   t8,0(t4)
    sb   t7,1(t4)
    addiu t4,t4,2
    addiu t5,t5,-1
    bnez t5,@@row
    addiu t2,t2,LINE_BYTES
    andi t6,t6,0xFFFE
    beqz t6,@@skip          ; nothing to draw here (spaces cost no cell)
    ori  t0,zero,16
    subu t0,t0,s2
    sll  t0,t0,4
    sltu t0,s5,t0
    beqz t0,@@skip          ; past the last slot's VRAM row
    sltiu t0,s5,255
    beqz t0,@@skip
    andi t0,s5,63
    bnez t0,@@no_sync
    nop
    beqz s5,@@no_sync
    nop
    jal  DRAWSYNC           ; the frame holds 64 cells: let the uploads finish before reusing it
    move a0,zero
@@no_sync:
    andi t0,s5,63
    sll  t0,t0,7
    addiu a1,sp,0x18
    addu a1,a1,t0
    sw   a1,0x2048(sp)
    lbu  a2,0x2018(sp)
    la   a0,cell_rows
    jal  RASTER
    nop
    andi t0,s5,15
    sll  t0,t0,2
    addiu t0,t0,0x140
    sh   t0,0x10(sp)
    srl  t0,s5,4
    addu t0,t0,s2
    sll  t0,t0,4
    addiu t0,t0,0x100
    sh   t0,0x12(sp)
    ori  t0,zero,4
    sh   t0,0x14(sp)
    ori  t0,zero,16
    sh   t0,0x16(sp)
    lw   a1,0x2048(sp)
    jal  LOADIMAGE
    addiu a0,sp,0x10
    sll  t0,s5,1
    addu t0,t0,s5
    sll  t0,t0,1
    sll  t1,s2,1
    addu t1,t1,s2
    sll  t1,t1,5
    addu t0,t0,t1
    la   t1,RECORDS
    addu t0,t0,t1
    lw   t2,0x2038(sp)
    nop
    sh   t2,0(t0)
    sh   s7,2(t0)
    sb   fp,4(t0)
    addiu s5,s5,1
    la   t1,SLOTS
    addu t1,t1,s0
    sb   s5,3(t1)
@@skip:
    lw   t0,0x2038(sp)
    nop
    addiu t0,t0,1
    b    @@cell
    sw   t0,0x2038(sp)
@@done:
    lw   ra,0x2030(sp)
    nop
@@out:
    jr   ra
    nop

; pen_step(v0, v1 = decoded item, a1 = pen) -> a1
pen_step:
    ori  t0,zero,1
    beq  v0,t0,@@english
    ori  t0,zero,2
    beq  v0,t0,@@japanese
    ori  t0,zero,5
    beq  v0,t0,@@advance
    ori  t0,zero,6
    beq  v0,t0,snap
    nop
    jr   ra
    nop
@@english:
    lbu  t0,0(v1)
    addiu a1,a1,1
    jr   ra
    addu a1,a1,t0
@@japanese:
    jr   ra
    addiu a1,a1,CELL
@@advance:
    jr   ra
    addu a1,a1,v1

; vlen(a0 = text) -> v0: strlen for layout code, which reckons 2 bytes = one 13 px character. Counts the drawn width
; in 13 px steps, plus the 4 bytes of each colour or newline code the callers allow for.
vlen:
    addiu sp,sp,-0x28
    sw   ra,0x24(sp)
    sw   s1,0x20(sp)
    sw   s2,0x1C(sp)
    sw   s3,0x18(sp)
    move s1,a0
    beqz a0,@@out
    move v0,zero
    move s2,zero
    move s3,zero
@@next:
    jal  decode
    nop
    beqz v0,@@end
    ori  t0,zero,3
    beq  v0,t0,@@newline
    ori  t0,zero,4
    beq  v0,t0,@@colour
    nop
    jal  pen_step
    move a1,s2
    b    @@next
    move s2,a1
@@newline:
    jal  cells2
    nop
    addu s3,s3,v0
    move s2,zero
@@colour:
    b    @@next
    addiu s3,s3,4
@@end:
    jal  cells2
    nop
    addu v0,s3,v0
@@out:
    lw   s3,0x18(sp)
    lw   s2,0x1C(sp)
    lw   s1,0x20(sp)
    lw   ra,0x24(sp)
    nop
    jr   ra
    addiu sp,sp,0x28
; buf_len() -> v0 = vlen(TEXT_BUFFER); stands in for loops in the middle of a routine, so every other register stays
buf_len:
    addiu sp,sp,-0x58
    sw   ra,0x54(sp)
    sw   v1,0x10(sp)
    sw   a0,0x14(sp)
    sw   a1,0x18(sp)
    sw   a2,0x1C(sp)
    sw   a3,0x20(sp)
    sw   t0,0x24(sp)
    sw   t1,0x28(sp)
    sw   t2,0x2C(sp)
    sw   t3,0x30(sp)
    sw   t4,0x34(sp)
    sw   t5,0x38(sp)
    sw   t6,0x3C(sp)
    sw   t7,0x40(sp)
    sw   t8,0x44(sp)
    sw   t9,0x48(sp)
    lui  a0,hi(TEXT_BUFFER)
    jal  vlen
    addiu a0,a0,lo(TEXT_BUFFER)
    lw   t9,0x48(sp)
    lw   t8,0x44(sp)
    lw   t7,0x40(sp)
    lw   t6,0x3C(sp)
    lw   t5,0x38(sp)
    lw   t4,0x34(sp)
    lw   t3,0x30(sp)
    lw   t2,0x2C(sp)
    lw   t1,0x28(sp)
    lw   t0,0x24(sp)
    lw   a3,0x20(sp)
    lw   a2,0x1C(sp)
    lw   a1,0x18(sp)
    lw   a0,0x14(sp)
    lw   v1,0x10(sp)
    lw   ra,0x54(sp)
    nop
    jr   ra
    addiu sp,sp,0x58

; half_px(a0 = text of one line) -> v0 = half its width in px
half_px:
    addiu sp,sp,-0x18
    sw   ra,0x10(sp)
    jal  vlen
    nop
    lw   ra,0x10(sp)
    addiu t0,t0,1 - CELL    ; cells2 left the width + 12 there
    srl  v0,t0,1
    jr   ra
    addiu sp,sp,0x18
cells2:                     ; v0 = 2 * ceil(s2 / 13)
    addiu t0,s2,CELL - 1
    ori  t1,zero,CELL
    divu t0,t1
    mflo v0
    jr   ra
    sll  v0,v0,1

; box_measure(s1 = text) -> a3 = widest line in px, t0 = lines; keeps the other registers its caller still needs
box_measure:
    addiu sp,sp,-0x38
    sw   ra,0x34(sp)
    sw   s1,0x30(sp)
    sw   s2,0x2C(sp)
    sw   s3,0x28(sp)
    sw   a0,0x24(sp)
    sw   t5,0x20(sp)
    sw   t6,0x1C(sp)
    move s2,zero            ; widest
    ori  s3,zero,1          ; lines
    sw   zero,0x18(sp)      ; pen
@@next:
    jal  decode
    nop
    beqz v0,@@end
    ori  t0,zero,3
    beq  v0,t0,@@newline
    lw   a1,0x18(sp)
    jal  pen_step
    nop
    b    @@next
    sw   a1,0x18(sp)
@@newline:
    addiu s3,s3,1
    sltu t1,s2,a1
    beqz t1,@@next
    sw   zero,0x18(sp)
    b    @@next
    move s2,a1
@@end:
    lw   a1,0x18(sp)
    move a3,s2
    sltu t1,s2,a1
    beqz t1,@@out
    move t0,s3
    move a3,a1
@@out:
    lw   t6,0x1C(sp)
    lw   t5,0x20(sp)
    lw   a0,0x24(sp)
    lw   s3,0x28(sp)
    lw   s2,0x2C(sp)
    lw   s1,0x30(sp)
    lw   ra,0x34(sp)
    nop
    jr   ra
    addiu sp,sp,0x38

; small_text(a0 = text, a1 = x, a2 = y, a3 = sprite, 0 = only measure) -> v0 = x behind the text: the 8x8 font of the
; menu atlas (letters redrawn 5 px wide)
small_text:
    addiu sp,sp,-0x28
    sw   ra,0x24(sp)
    sw   s0,0x10(sp)
    sw   s1,0x14(sp)
    sw   s2,0x18(sp)
    sw   s3,0x1C(sp)
    move s0,a0
    move s1,a3
    move s2,a1
    move s3,a2
@@next:
    lbu  t0,0(s0)
    nop
    beqz t0,@@end
    sltiu t1,t0,0x80
    bnez t1,@@ascii
    addiu s0,s0,1
    lbu  t1,0(s0)
    nop
    sll  t0,t0,8
    beqz t1,@@end
    or   t0,t0,t1
    addiu s0,s0,1
    ori  t2,zero,0x824F
    subu t1,t0,t2
    sltiu t2,t1,10
    bnez t2,@@map
    addiu t1,t1,0x10
    ori  t2,zero,0x8260
    subu t1,t0,t2
    sltiu t2,t1,26
    bnez t2,@@map
    addiu t1,t1,0x21
    ori  t2,zero,0x8281
    subu t1,t0,t2
    sltiu t2,t1,26
    bnez t2,@@map
    addiu t1,t1,0x41
    ori  t1,zero,0x81AD
    beq  t0,t1,@@move       ; number padding: a digit's width
    ori  t3,zero,6
    ori  t1,zero,0x8140
    beq  t0,t1,@@space
    ori  t3,zero,9
    ori  t1,zero,0x817C     ; a full-width minus (empty party slots): the long dash's tile
    bne  t0,t1,@@symbols
    nop
    ori  t0,zero,0x815B
@@symbols:
    la   t2,SMALL_SYMS      ; the symbols, still at their old tiles
    ori  t4,zero,0x48
@@symbol:
    lhu  t1,0(t2)
    addiu t2,t2,2
    beq  t1,t0,@@tile
    ori  t5,zero,0xF8
    addiu t4,t4,8
    sltiu t1,t4,0x48 + 13 * 8
    bnez t1,@@symbol
    nop
    ori  t1,zero,0x1F       ; no tile (kana): a question mark
@@map:                      ; t1 = character - 0x20
    la   t2,small_font
    sll  t1,t1,2
    addu t2,t2,t1
    lbu  t4,0(t2)           ; u
    lbu  t5,1(t2)           ; v, 0 = nothing to draw
    lbu  t3,2(t2)           ; advance
    beqz t5,@@move
    nop
@@tile:
    beqz s1,@@move
    nop
    sb   t4,0xE(s1)
    sb   t5,0xF(s1)
    sh   s2,4(s1)
    sh   s3,6(s1)
    addu s2,s2,t3
    lui  v0,hi(OT_INDEX)
    lh   v0,lo(OT_INDEX)(v0)
    la   a2,OTAG
    sll  a1,v0,2
    addu a1,a1,v0
    sll  a1,a1,2
    addu a1,a1,a2
    move a0,s1
    jal  SORTSPRITE
    move a2,zero
    b    @@next
    nop
@@ascii:
    ori  t1,zero,0x0E
    beq  t0,t1,@@ref
    addiu t1,t0,-0x20
    bgez t1,@@map
    nop
    b    @@next             ; newline and px advance: not used in this font
    nop
@@ref:
    enter_ref s0
    b    @@next
    nop
@@space:                    ; on the stat bar the next number starts at its Japanese column, 9 px per 2 bytes
    la   t4,stat_bar
    lw   t5,0(t4)           ; the row's text, 0 = not the bar
    nop
    beqz t5,@@move
    subu t5,s0,t5           ; bytes so far, one more after a name of odd length
    srl  t5,t5,1
    sll  t5,t5,1
    sll  t1,t5,3
    addu t1,t1,t5
    srl  t1,t1,1
    lw   s2,4(t4)
    lw   t4,8(t4)           ; the row's entry in stat_rows
    addu s2,s2,t1
    lw   t2,0(t4)
    nop
    sltu t2,t5,t2
    bnez t2,@@bar_shift
    lw   t3,4(t4)           ; the first number's shift
    lw   t3,8(t4)           ; the later ones'
@@bar_shift:
    b    @@next
    addu s2,s2,t3
@@move:
    b    @@next
    addu s2,s2,t3
@@end:
    la   t2,ref_ret
    lw   t1,0(t2)
    sw   zero,0(t2)
    beqz t1,@@return
    nop
    b    @@next
    move s0,t1
@@return:
    move v0,s2
    lw   s3,0x1C(sp)
    lw   s2,0x18(sp)
    lw   s1,0x14(sp)
    lw   s0,0x10(sp)
    lw   ra,0x24(sp)
    nop
    jr   ra
    addiu sp,sp,0x28

; a team's name (arguments of small_text): the original starts 8 letters of 8 px left of the bar's middle; centre it
team_name:
    addiu sp,sp,-0x28
    sw   ra,0x20(sp)
    sw   a0,0x10(sp)
    sw   a1,0x14(sp)
    sw   a2,0x18(sp)
    sw   a3,0x1C(sp)
    move a1,zero
    jal  small_text
    move a3,zero
    lw   a1,0x14(sp)
    srl  v0,v0,1
    addiu a1,a1,32
    subu a1,a1,v0
    lw   a0,0x10(sp)
    lw   a2,0x18(sp)
    lw   a3,0x1C(sp)
    lw   ra,0x20(sp)
    j    small_text
    addiu sp,sp,0x28

; date_num(a0 = number): appends it to TEXT_BUFFER; the original's version pads it to two cells
date_num:
    move a1,a0
    lui  a0,hi(TEXT_BUFFER)
    addiu a0,a0,lo(TEXT_BUFFER)
    j    0x800E9370
    move a2,zero

; the bar under the party lists: its labels are one picture, its numbers two strings padded for 9 px letters
stat_row_1:
    la   t0,stat_rows
    b    stat_row
    nop
stat_row_2:
    la   t0,stat_rows + 12
stat_row:
    la   t1,stat_bar
    sw   a0,0(t1)
    sw   a1,4(t1)
    sw   t0,8(t1)
    addiu sp,sp,-0x18
    sw   ra,0x10(sp)
    jal  small_text
    nop
    la   t1,stat_bar
    sw   zero,0(t1)
    lw   ra,0x10(sp)
    nop
    jr   ra
    addiu sp,sp,0x18

; one of a round title's three pictures (arguments of SPRITE). The final's last one was the 戦 it shared with 1回戦:
; FINAL needs two, so 0x60 as the last texture column means "skip it and centre the others"
ROUND_U     equ 0x8015D27E  ; the pictures' texture columns
round_title:
    lui  t0,hi(ROUND_U + 4)
    lh   t0,lo(ROUND_U + 4)(t0)
    ori  t1,zero,0x60
    bne  t0,t1,@@draw
    lw   t0,0x10(sp)
    nop
    beq  t0,t1,@@skip
    nop
    addiu a0,a0,16
@@draw:
    j    SPRITE
    nop
@@skip:
    jr   ra
    nop

; copy_text(at = dest, t8 = text, t8's and t9's old values at 0 and 4(sp)): the inline literal copies call it through
; one stub each (tools/insert.py), so it must leave every register but at and ra alone
copy_text:
    sw   t9,4(sp)
@@loop:
    lbu  t9,0(t8)
    addiu t8,t8,1
    sb   t9,0(at)
    bnez t9,@@loop
    addiu at,at,1
    lw   t9,4(sp)
    lw   t8,0(sp)
    jr   ra
    addiu sp,sp,8

.align 4
font_en:
    .incbin FONT_BIN
small_font:
    .incbin SMALL_BIN
.align 4
stat_bar:                   ; text of the row being drawn (0 = none), its x, its entry below
    .word 0, 0, 0
stat_rows:                  ; numbers starting before this many bytes, px to move those by, px for the others
    .word 22, 19, -3        ; level (after names of up to 91 px) and HP
    .word 10, 0, 9          ; attack, then defense, speed, magic: at the right of their three cells
ref_table:                  ; address of the pointer list and its length, written by tools/insert.py
    .word 0, 0
ref_ret:
    .word 0
cell_rows:
    .fill 24
blank_name:
    .dh 0x4081, 0x4081, 0x4081, 0x4081, 0x4081, 0x4081, 0x4081, 0x4081, 0  ; 8 full-width spaces
.align 4
line:
    .fill LINE_BYTES * 11
.align 4
free_end:
.close
