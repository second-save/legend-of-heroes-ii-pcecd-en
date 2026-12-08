; Half-width English for the chapter demos' printer (tools/demos.py assembles this once per slot with ORG set
; to that slot's free space). The printer reads every character as two bytes into $F9/$F8 and asks the System
; Card for its 12x12 bitmap (EX_GETFNT, buffer at ($FA): 16 rows x 2 bytes, left-aligned). English is stored
; as pairs of ASCII letters: $F9 < $80 is never a Shift-JIS lead byte, so the cell is built here from two 6x12
; glyphs of the same font as the dialogue printer (96 glyphs x 16 bytes, rows in bits 7..2; tools/font.py).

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

.DEFINE GETFNT $E060

.BANK 0 SLOT 0
.ORGA ORG
glyph:  lda $F9
        bpl +
        jmp GETFNT
+       sec
        sbc #$20
        stz.w @l+2          ; .w: these operands live in this (RAM) code, not in zero page
        asl a               ; x16 into 16 bits (index <= 95: the first shift cannot carry)
        asl a
        rol.w @l+2
        asl a
        rol.w @l+2
        asl a
        rol.w @l+2
        clc
        adc #<font
        sta.w @l+1
        lda.w @l+2
        adc #>font
        sta.w @l+2
        lda $F8
        sec
        sbc #$20
        stz.w @r+2
        asl a
        asl a
        rol.w @r+2
        asl a
        rol.w @r+2
        asl a
        rol.w @r+2
        clc
        adc #<font
        sta.w @r+1
        lda.w @r+2
        adc #>font
        sta.w @r+2
        ldy #31             ; rows 12-15 stay empty
        cla
-       sta ($FA),y
        dey
        cpy #23
        bne -
        ldx #11
@row:
@r:     lda $FFFF,x         ; right glyph row: 6 pixels in bits 7..2
        stz.w @t+1
        asl a               ; pixels 6-11 of the cell: two into the first byte, four into the second
        rol.w @t+1
        asl a
        rol.w @t+1
        sta ($FA),y
        dey
@l:     lda $FFFF,x         ; left glyph row
@t:     ora #$00
        sta ($FA),y
        dey
        dex
        bpl @row
        cla
        rts

.IFDEF ENDING
; Slot 29 (ending, staff roll): its reader sends a byte 20-7F to its own 8 px capitals ($757B). Here that
; byte and the next one become one cell of the two-byte path instead ($73FA, which draws through `glyph`).
pair:   lda $F9
        cmp #$2F
        bne +
        jsr $72DA           ; peek at the next byte
        cmp #$2A
        bne +
        jmp $757B           ; a line "/*" ends the page: the program's own handling
+       jsr $72CF           ; next byte = the right-hand letter
        sta $F8
        jmp $73FA
.ENDIF
font:
        .DSB 96*16, 0       ; filled by tools/demos.py
glyph_end:
