; Subtitles for the voiced start of the ending (slot 26: same engine as slot 20, see opening.s). The scene fills
; RAM and VRAM, so tools/demos.py pre-renders every line as sprite cells and stores them on the disc with a
; list of records; this code (in the two FF runs of the slot's image, ORG and DATA) only copies them:
;   $5589 JSR CD_PLAY -> play   AD_TRANS the records and cells to ADPCM $6000 (the scene's own ADPCM sounds are
;                               at $0000-$5FFF), then CD_PLAY; the clock starts when the track plays
;   $401C JSR $4037   -> frame  when the clock reaches the next record: hide, or AD_READ its cells into VRAM
; Record: frame (2), cells n (0 = hide), colour (2, palette 10 colour 1), ADPCM address of its cells (2), then n
; times VRAM address (2), SAT pattern (2), screen column (1). A cell = planes 0-1 (64 bytes); planes 2-3 are
; cleared here. The VRAM blocks of each line were measured idle in Mesen while it shows (tools/lua/vramuse.lua).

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
.DEFINE AD_TRANS $E033
.DEFINE AD_READ $E036
.DEFINE NEXT $4037      ; see opening.s for these addresses of the program
.DEFINE CLOCK $2F
.DEFINE SATB $2214
.DEFINE RESERVE $30DC
.DEFINE PAL $2EFD
.DEFINE NCELL 16
.DEFINE LINE 64+204
.DEFINE ATTR $8A
.DEFINE ADPCM $6000

.BANK 0 SLOT 0
.ORGA ORG

play:   tii $20F8, zsave, 8     ; the caller's CD_PLAY arguments
        lda #SECTORS
        sta $F8
        stz $FA
        lda #>ADPCM
        sta $FB
        lda #LBA >> 16
        sta $FC
        lda #(LBA >> 8) & 255
        sta $FD
        lda #LBA & 255
        sta $FE
        stz $FF
        jsr AD_TRANS
        tii zsave, $20F8, 8
        jsr CD_PLAY             ; returns once the track plays
        cmp #0
        bne +                   ; error: the program tries again
        lda CLOCK
        sta.w last
        stz.w clk
        stz.w clk+1
        stz.w rp
        lda #>ADPCM
        sta.w rp+1
        jsr fetch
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
+       lda.w clk+1
        cmp.w rec+1
        bcc @pal
        bne +
        lda.w clk
        cmp.w rec
        bcc @pal
+       jsr show
        jsr fetch
        smb2 $38                ; the IRQ uploads the palette buffer (with the colour set just below)
@pal:   lda.w colour            ; every frame: fades rewrite the palette buffer
        sta PAL
        lda.w colour+1
        sta PAL+1
        stz PAL+2               ; colour 2 = black outline
        stz PAL+3
@done:  jmp NEXT

show:   jsr hide
        lda.w rec+3
        sta.w colour
        lda.w rec+4
        sta.w colour+1
        lda.w rec+2
        bne +
        rts
+       tii $20F8, zsave, 8
        lda.w rec+5
        sta.w ap
        lda.w rec+6
        sta.w ap+1
        lda.w rec+2
        sta.w cnt
        clx
@cell:  lda #64
        sta $F8
        stz $F9
        lda.w ap
        sta $FC
        lda.w ap+1
        sta $FD
        lda.w rec+7,x           ; VRAM address
        sta $FA
        lda.w rec+8,x
        sta $FB
        lda #$FF                ; to VRAM
        sta $FF
        phx
        jsr AD_READ             ; planes 0-1
        plx
        lda.w ap
        clc
        adc #64
        sta.w ap
        bcc +
        inc.w ap+1
+       lda #0                  ; planes 2-3: MAWR = cell + 32, 32 zero words
        sta $F7
        st0 #0
        lda.w rec+7,x
        clc
        adc #32
        sta.w $0002
        lda.w rec+8,x
        adc #0
        sta.w $0003
        lda #2
        sta $F7
        st0 #2
        ldy #32
-       st1 #0
        st2 #0
        dey
        bne -
        txa
        clc
        adc #5
        tax
        dec.w cnt
        bne @cell
        jsr satpos
        clx
@sat:   st1 #<LINE
        st2 #>LINE
        lda.w rec+11,x          ; x = 32 + 16 * column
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
        lda.w rec+9,x
        sta.w $0002
        lda.w rec+10,x
        sta.w $0003
        st1 #ATTR
        st2 #0
        txa
        clc
        adc #5
        tax
        dec.w cnt
        bne @sat
        tii zsave, $20F8, 8
        rts

code_end:

.ORGA DATA              ; the second FF run: variables, then the rest of the code
on:     .db 0
last:   .db 0
clk:    .dw 0
rp:     .dw 0
ap:     .dw 0
cnt:    .db 0
colour: .dw $1FF
zsave:  .dsb 8, 0
rec:    .dsb 7+5*NCELL, 0

; the record at rp -> rec, rp to the next one
fetch:  tii $20F8, zsave, 8
        lda #7+5*NCELL
        sta $F8
        stz $F9
        lda #<rec
        sta $FA
        lda #>rec
        sta $FB
        lda.w rp
        sta $FC
        lda.w rp+1
        sta $FD
        stz $FF                 ; to local RAM
        jsr AD_READ
        lda.w rec+2             ; rp += 7 + 5n
        asl a
        asl a
        clc
        adc.w rec+2
        clc
        adc #7
        clc
        adc.w rp
        sta.w rp
        bcc +
        inc.w rp+1
+       tii zsave, $20F8, 8
        rts

; SAT entries: while a line of n cells is up, 0-3 are zero (the scene shows the first 16 words of the SAT as a
; blank background tile), 4..3+n are ours and the program's sprite builder starts at RESERVE = 4+n. With no line
; RESERVE is 0 and the scene has all 64 entries (the dragon uses 48); the builder clears what it leaves behind.
satpos: lda.w rec+2             ; RESERVE = 4 + n, cnt = n, entries 0-3 zero, MAWR at entry 4
        sta.w cnt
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
data_end:
