; Subtitles for the voiced opening (slot 20: the attract loop and what New Game plays first). tools/demos.py
; assembles this at ORG (the slot's free FF run, which is RAM: variables and buffers live here), fills `font`,
; the event table and the strings, and hooks two calls of the program:
;   $5518 JSR CD_PLAY -> play   (clock starts when the music and voice start)
;   $401C JSR $4037   -> frame  (end of the program's main loop, once a frame, main thread)
; A line is drawn once, when its time comes, into 16 sprite cells of VRAM that the opening never uses, as white
; letters (the 6x12 font of the dialogue) with a black outline, sprite palette 10. The program's sprite builder
; starts at SAT entry $30DC: while a line is up it is 4 + the line's cells (see satpos).
; The program's vsync IRQ keeps the VDC register select in $F7 and never touches MAWR, so VRAM writes here are safe.
; Zero page $F8-$FF (System Card argument bytes) is saved and restored around the drawing.

.MEMORYMAP
DEFAULTSLOT 0
SLOT 0 $4000 $C000
.ENDME
.ROMBANKMAP
BANKSTOTAL 1
BANKSIZE $C000
BANKS 1
.ENDRO
.EMPTYFILL $FF

.DEFINE CD_PLAY $E012
.DEFINE NEXT $4037      ; the program's own call at $401C (SMB1 $38: frame ready for the IRQ)
.DEFINE CLOCK $2F       ; zero page, bumped by the program's vsync IRQ (it matched real frames in Mesen)
.DEFINE SATB $2214      ; VRAM word address of the SAT (the program's)
.DEFINE RESERVE $30DC   ; first SAT entry the program's sprite builder writes
.DEFINE PAL $2EFD       ; program palette buffer $2BBB, sprite palette 10 colour 1 = $2BBB + 2 * (256 + 160 + 1)
.DEFINE NCELL 16
.DEFINE LINE 64+204     ; SAT y of the cells (64 = first displayed line); letters on rows 2-13 of the cell
.DEFINE ATTR $8A        ; palette 10, in front of the background, 16x16
.DEFINE P $FA           ; zero page pointers (saved)
.DEFINE Q $FC
.DEFINE S $FE

.BANK 0 SLOT 0
.ORGA ORG

play:   jsr CD_PLAY             ; returns once the track plays (after a seek of about 2 s)
        cmp #0
        bne +                   ; error: the program tries again
        lda CLOCK
        sta.w last
        stz.w clk
        stz.w clk+1
        stz.w idx
        lda #1
        sta.w on
        cla
+       rts

frame:  lda.w on
        beq @done
        lda CLOCK               ; clk += frames since the last call
        tax
        sec
        sbc.w last
        stx.w last
        clc
        adc.w clk
        sta.w clk
        bcc +
        inc.w clk+1
+       lda #$FF                ; white, black (every frame: fades rewrite the buffer)
        sta PAL
        lda #$01
        sta PAL+1
        stz PAL+2
        stz PAL+3
        ldx.w idx
        lda.w clk+1
        cmp.w evhi,x
        bcc @done
        bne +
        lda.w clk
        cmp.w evlo,x
        bcc @done
+       inc.w idx
        lda.w txhi,x
        beq @off
        sta.w ptr+1
        lda.w txlo,x
        sta.w ptr
        jsr draw
        smb2 $38                ; the IRQ uploads the palette buffer
        bra @done
@off:   jsr hide
@done:  jmp NEXT

; SAT entries: while a line of n cells is up, 0-3 are zero (the scenes of this engine show the first 16 words
; of the SAT as a blank background tile), 4..3+n are ours and the program's sprite builder starts at
; RESERVE = 4+n. With no line RESERVE is 0 and the scene has all 64 entries; the builder clears what it leaves.
satpos: lda.w ncell             ; RESERVE = 4 + n, entries 0-3 zero, MAWR at entry 4
        clc
        adc #4
        sta RESERVE
        jsr sat0
        ldx #16
        bra wipe

sat0:   stz $F7                 ; MAWR = SAT, then select the data register
        st0 #0
        lda SATB
        sta.w $0002
        lda SATB+1
        sta.w $0003
        lda #2
        sta $F7
        st0 #2
        rts

hide:   jsr sat0                ; zero entries 0..RESERVE-1 (ours), give them back to the builder
        lda RESERVE
        stz RESERVE
        asl a
        asl a
        beq +
        tax
wipe:   st1 #0
        st2 #0
        dex
        bne wipe
+       rts

; string at ptr: x of the first letter, first cell, number of cells, ASCII letters, 0
draw:   jsr hide                ; blank while the cells are redrawn (it can take more than a frame)
        tii $20F8, zsave, 8
        lda.w ptr
        sta S
        lda.w ptr+1
        sta S+1
        tai zero, buf, 16*32
        tai zero, halo, 18*32
        lda (S)
        sta.w xpos
        ldy #1
        lda (S),y
        sta.w c0
        iny
        lda (S),y
        sta.w ncell
        lda S
        clc
        adc #3
        sta S
        bcc @char
        inc S+1
@char:  lda (S)
        bne +
        jmp shade
+       sec
        sbc #$20
        stz.w @g+2              ; glyph address = font + 16 * (letter - $20)
        asl a
        asl a
        rol.w @g+2
        asl a
        rol.w @g+2
        asl a
        rol.w @g+2
        clc
        adc #<font
        sta.w @g+1
        lda.w @g+2
        adc #>font
        sta.w @g+2
        lda.w xpos              ; P = row 2 of buf, byte xpos / 8
        lsr a
        lsr a
        lsr a
        clc
        adc #<(buf+64)
        sta P
        cla
        adc #>(buf+64)
        sta P+1
        lda.w xpos
        and #7
        sta.w sh
        ldx #0
@row:
@g:     lda $FFFF,x             ; 6 pixels in bits 7..2
        sta.w hi
        stz.w lo
        ldy.w sh
        beq +
-       lsr.w hi
        ror.w lo
        dey
        bne -
+       lda.w hi
        ora (P)
        sta (P)
        ldy #1
        lda.w lo
        ora (P),y
        sta (P),y
        lda P
        clc
        adc #32
        sta P
        bcc +
        inc P+1
+       inx
        cpx #12
        bne @row
        lda.w xpos
        clc
        adc #6
        sta.w xpos
        inc S
        bne +
        inc S+1
+       jmp @char

; halo row r+1 = buf row r | itself shifted one pixel left and right (rows 0 and 17 stay empty)
shade:  lda #<buf
        sta P
        lda #>buf
        sta P+1
        lda #<(halo+32)
        sta Q
        lda #>(halo+32)
        sta Q+1
        lda #16
        sta.w cnt
@hrow:  clc
        cly
        ldx #32
-       lda (P),y               ; carry = bit 0 of the byte on the left
        ror a
        ora (P),y
        sta (Q),y
        iny
        dex
        bne -
        clc
        ldy #31
-       lda (P),y               ; carry = bit 7 of the byte on the right
        rol a
        ora (Q),y
        sta (Q),y
        dey
        bpl -
        jsr down
        dec.w cnt
        bne @hrow

; each cell: plane 0 = letters, plane 1 = outline (halo rows r..r+2 minus the letters), planes 2-3 empty
        stz.w j
@cell:  ldx.w j
        lda #0
        sta $F7
        st0 #0
        lda.w cello,x
        sta.w $0002
        lda.w cellhi,x
        sta.w $0003
        lda #2
        sta $F7
        st0 #2
        txa
        clc
        adc.w c0
        asl a
        sta.w col
        jsr point
        ldx #16
-       ldy #1                  ; low byte = right 8 pixels
        lda (P),y
        sta.w $0002
        lda (P)
        sta.w $0003
        jsr down
        dex
        bne -
        jsr point
        ldx #16
-       ldy #1
        jsr outl
        sta.w $0002
        cly
        jsr outl
        sta.w $0003
        jsr down
        dex
        bne -
        ldx #32
-       st1 #0
        st2 #0
        dex
        bne -
        inc.w j
        lda.w j
        cmp.w ncell
        bne @cell

        jsr satpos
        clx
@sat:   lda #<LINE
        sta.w $0002
        lda #>LINE
        sta.w $0003
        txa
        clc
        adc.w c0
        asl a
        asl a
        asl a
        asl a
        clc
        adc #32
        sta.w $0002
        cla
        adc #0
        sta.w $0003
        lda.w patlo,x
        sta.w $0002
        lda.w pathi,x
        sta.w $0003
        lda #ATTR
        sta.w $0002
        st2 #0
        inx
        cpx.w ncell
        bne @sat
        tii zsave, $20F8, 8
        rts

point:  lda.w col               ; P = buf + col, Q = halo + col
        clc
        adc #<buf
        sta P
        cla
        adc #>buf
        sta P+1
        lda.w col
        clc
        adc #<halo
        sta Q
        cla
        adc #>halo
        sta Q+1
        rts

down:   lda P                   ; P and Q one row down
        clc
        adc #32
        sta P
        bcc +
        inc P+1
+       lda Q
        clc
        adc #32
        sta Q
        bcc +
        inc Q+1
+       rts

outl:   lda (P),y               ; Y = byte 0 or 1 of the row
        eor #$FF
        sta.w t
        lda (Q),y
        sta.w t2
        tya
        clc
        adc #32
        tay
        lda (Q),y
        ora.w t2
        sta.w t2
        tya
        clc
        adc #32
        tay
        lda (Q),y
        ora.w t2
        and.w t
        rts

; 16 cells of 64 VRAM words, never used by the opening (measured in Mesen at 13 moments, tools/demos.py)
cello:  .db $00, $40, $80, $40, $80, $C0, $80, $C0, $C0, $00, $40, $00, $40, $00, $00, $80
cellhi: .db $7E, $7E, $7E, $74, $74, $74, $3C, $3C, $41, $50, $40, $45, $4A, $52, $66, $66
patlo:  .db $F0, $F2, $F4, $A2, $A4, $A6, $E4, $E6, $0E, $80, $02, $28, $52, $90, $30, $34
pathi:  .db $03, $03, $03, $03, $03, $03, $01, $01, $02, $02, $02, $02, $02, $02, $03, $03

on:     .db 0
last:   .db 0
clk:    .dw 0
idx:    .db 0
ptr:    .dw 0
xpos:   .db 0
c0:     .db 0
ncell:  .db 0
sh:     .db 0
hi:     .db 0
lo:     .db 0
cnt:    .db 0
j:      .db 0
col:    .db 0
t:      .db 0
t2:     .db 0
zero:   .dw 0
zsave:  .dsb 8, 0
evlo:   .dsb 128, $FF           ; events: frame since CD_PLAY (lo, hi), string (lo, hi; hi 0 = hide)
evhi:   .dsb 128, $FF
txlo:   .dsb 128, 0
txhi:   .dsb 128, 0
buf:    .dsb 16*32, 0           ; letters, 256 x 16 pixels
halo:   .dsb 18*32, 0
font:   .dsb 96*16, 0
strings:
