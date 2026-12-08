; Half-width English for the dialogue printer (main program, slot 01). Assembled and applied by
; tools/patch_engine.py: only the .ORGA ranges below are copied, each over bytes checked first.
;
; The printer (bank $71, $6709) draws one 12x12 cell per character: a one-byte code 20-7F goes through $69C0,
; which turned it into a Shift-JIS code in $F8/$F9 for the 12x12 drawer (bank $6C, $6000 -> $60D2 fetches the
; bitmap into $309B: 12 rows x 2 bytes, left-aligned).
; Now: a code 20-7F is an ASCII letter. The hook takes the next byte too when it is also 20-7F (not 60, the
; game's cell skip) and leaves $F9 = left letter, $F8 = right letter (a space when there is none). $F9 < $80
; can never be a Shift-JIS lead byte, so the drawer's bitmap fetch knows to build the cell from two 6x12
; glyphs of the font at `font` (96 glyphs x 16 bytes, rows in bits 7..2; tools/font.py).

.MEMORYMAP
DEFAULTSLOT 0
SLOT 0 $6000 $2000
.ENDME
.ROMBANKMAP
BANKSTOTAL 2
BANKSIZE $2000
BANKS 2
.ENDRO
.EMPTYFILL $FF

.DEFINE NEXTBYTE $5021      ; next script byte -> A (clobbers X)
.DEFINE CUSTOM   $60EA      ; the game's own four custom glyphs (carry clear = bitmap ready)
.DEFINE BUF      $309B

; ---- bank $71: printer ------------------------------------------------------------------------------------
.BANK 0 SLOT 0
.ORGA $69F5                 ; was: ADC #$E0 / ASL / TAY (table lookup of the one-byte kana)
        jmp pair

.ORGA $73FB                 ; free (FF) to the end of the bank
pair:   lda $F9
        pha
        jsr NEXTBYTE
        cmp #$20
        bcc @unread
        cmp #$80
        bcs @unread
        cmp #$60
        bne @ok
@unread:
        lda $7C             ; put the byte back
        bne +
        dec $7D
+       dec $7C
        lda #$20
@ok:    sta $F8
        pla
        sta $F9
        clc
        rts
pair_end:

; ---- bank $6C: 12x12 drawer -------------------------------------------------------------------------------
.BANK 1 SLOT 0
.ORGA $60D2                 ; was: JSR $60EA
        jsr glyph

.ORGA $7966                 ; free (FF) to the end of the bank
glyph:  lda $F9
        bpl +
        jmp CUSTOM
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
        ldy #11
@row:   tya
        asl a
        tax
@r:     lda $FFFF,y         ; right glyph row: 6 pixels in bits 7..2
        stz BUF+1,x
        asl a               ; pixels 6-11 of the cell: two into the first byte, four into the second
        rol BUF+1,x         ; (collect the two high bits)
        asl a
        rol BUF+1,x
        pha
        lda BUF+1,x
        sta.w @t+1
        pla
        sta BUF+1,x
@l:     lda $FFFF,y         ; left glyph row
@t:     ora #$00
        sta BUF,x
        dey
        bpl @row
        clc
        rts
font:
        .DSB 96*16, 0       ; filled by tools/patch_engine.py
glyph_end:
