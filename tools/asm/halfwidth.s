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
BANKSTOTAL 4
BANKSIZE $2000
BANKS 4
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
pair:   lda $2C0B           ; font mode 2 (code 06: numbers) draws the game's own narrow glyphs and only comes
        and #$03            ; here for a character that set lacks (the spaces that pad a number): a blank,
        cmp #$02            ; as a Shift-JIS space for the caller's font fetch, and no pairing
        bne +
        lda #$81
        sta $F9
        lda #$40
        sta $F8
        clc
        rts
+       lda pend.w          ; the last cell ended on half a letter (a code came next: end of a name, a colour)
        beq @first
        tax
        stz pend.w
        bbs3 $84,@direct    ; bit 3 of $84: the pen is $71/$72 itself, else the window cursor $73/$74
        lda $73             ; (x in 4 px units). If nothing moved since, draw that cell again with this
        cmp px.w            ; letter as its right half ("Slime A!", "Atlas's", not "Slime A !")
        bne @first
        lda $74
        cmp py.w
        bne @first
        sec
        lda $73
        sbc #$03
        sta $73
        bra @redo
@direct:
        lda $71
        cmp px.w
        bne @first
        lda $72
        cmp py.w
        bne @first
        sec
        lda $71
        sbc #$03
        sta $71
@redo:  lda $F9
        ora #$80            ; bit 7 tells glyph this cell is drawn a second time
        sta $F8
        stx $F9
        clc
        rts
@first: lda $F9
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
        pla
        pha
        sta pend.w          ; remember the half cell and where the cursor will be after it
        bbs3 $84,@dsave
        clc
        lda $73
        adc #$03
        sta px.w
        lda $74
        sta py.w
        bra @pad
@dsave: clc
        lda $71
        adc #$03
        sta px.w
        lda $72
        sta py.w
@pad:   lda #$20
@ok:    sta $F8
        pla
        sta $F9
        clc
        rts
pend:   .db 0               ; the program runs from RAM: these bytes are the hook's own variables
px:     .db 0
py:     .db 0
pair_end:

; ---- bank $6C: 12x12 drawer -------------------------------------------------------------------------------
.BANK 1 SLOT 0
.ORGA $60D2                 ; was: JSR $60EA
        jsr glyph

.ORGA $7966                 ; free (FF) to the end of the bank
; Colour: $6241 = the current one, $6245 sets A as current (the body of the game's colour codes). A cell drawn
; a second time keeps the colour of its first drawing (the last letter of a yellow name used to turn white
; with the letter after it); the next cell puts the text's colour back, unless a colour code came first.
swapped: .db 0             ; the hook's own variables (the program runs from RAM)
last:   .db 0               ; colour of the last cell drawn for the first time
back:   .db 0               ; colour to put back after a cell drawn a second time
glyph:  lsr.w swapped       ; the flag into carry, and cleared
        bcc +
        lda $6241
        cmp.w last
        bne +
        lda.w back
        jsr $6245
+       lda $F9
        bpl +
        jmp CUSTOM
+       ldx $6241
        lda $F8
        bpl @plain
        lda $F9             ; a space on the left has no colour to keep (" A" of "to Atlas")
        cmp #$20
        bne @again
@plain: stx.w last          ; (and falls through the test below, which then finds nothing to do)
@again: cpx.w last
        beq @go
        stx.w back
        lda.w last
        jsr $6245
        inc.w swapped
@go:    lda $F9
        jsr @addr
        stx.w @l+1          ; .w: these operands live in this (RAM) code, not in zero page
        sta.w @l+2
        lda $F8
        jsr @addr
        stx.w @r+1
        sta.w @r+2
        ldy #11
@row:   tya
        asl a
        tax
@r:     lda $FFFF,y         ; right glyph row: 6 pixels in bits 7..2
        sta BUF+1,x         ; pixels 6-11 of the cell: four into the second byte,
        asl BUF+1,x
        asl BUF+1,x
        asl a               ; two into the first: bits 7,6 round into bits 1,0
        rol a
        rol a
        and #$03
        sta.w @t+1
@l:     lda $FFFF,y         ; left glyph row
@t:     ora #$00
        sta BUF,x
        dey
        bpl @row
        clc
        rts
@addr:  and #$7F            ; letter in A (bit 7 = pair's mark) -> address of its 16 font bytes, low in X, high in A
        pha
        lsr a
        lsr a
        lsr a
        lsr a
        sta.w @h+1
        pla
        asl a
        asl a
        asl a
        asl a
        clc
        adc #<(font-$200)   ; the font starts at the space, $20
        tax
@h:     lda #$00
        adc #>(font-$200)
        rts
font:
        .DSB 96*16, 0       ; filled by tools/patch_engine.py
glyph_end:

; ---- word dictionary (tools/dictionary.py) ----------------------------------------------------------------
; A stored message goes through $7DDA (bank $6E), which copies it to the print buffer one byte at a time
; ($7D91 = next stored byte, $7F13 = put A in the buffer). Bytes F9/FA never occur in the Japanese dialogue:
; here F9/FA + n (1-250) stands for word n of page 0/1, and the word's letters go to the buffer instead.
; The words live in bank $6B, reached through the game's far call (JSR $480C / BIT addr = call in bank $6B;
; A, X, Y pass in, A and X come back).
.DEFINE STORED   $7D91
.DEFINE PUT      $7F13
.DEFINE FAR6B    $480C

.BANK 2 SLOT 0              ; bank $6E
.ORGA $7DDD                 ; was: CMP #$20 / BCC $7DE9 (control code)
        jmp dict
        nop

; ---- long messages ------------------------------------------------------------------------------------------
; The print buffer is 256 bytes ($30E5-$31E4; $31E5 is a variable) and a Japanese message never passes 253.
; English ones do. A dialogue message (caller $654C: copy, then print with $4F0F) is now copied and printed in
; parts: past 155 bytes the copy stops before the next line break, the caller prints the buffer and calls
; `resume`. Any other caller's text is cut at the buffer's end (the game printed a "too long!" warning there).
.DEFINE PRINT    $4F0F

.ORGA $655F                 ; was: JSR $481E / BIT $7DCA (far call of the copy)
        .dw dlg1

.ORGA $6561                 ; was: SMB3 $84 / JMP $4F0F
        jmp dlg2
        nop
        nop

.ORGA $7F20                 ; in "put a byte in the buffer", when the caller asked for the length check
        lda $7E             ; was: at $31E5, print the warning
        cmp #$E4
        lda $7F
        sbc #$31
        bcc +
        lda #$E4            ; stay on the last byte, so the 00 that ends the text lands inside the buffer
        sta $7E
+       pla
        rts
put_end:

.ORGA $7F3E                 ; free (FF) to the end of the bank
dict:   cmp #$20
        bcs +
        cmp #$0D            ; a line break...
        bne @ctl
        ldx dlgf.w          ; ...of a dialogue message...
        beq @ctl
        ldx $7EFA           ; ...not inside a joined piece...
        bne @ctl
        ldx $7F             ; ...with the buffer 155 bytes full ($3180):
        cpx #$31
        bcc @ctl
        ldx $7E
        cpx #$80
        bcc @ctl
        cla                 ; end the buffer here and go back to the caller, as the end of a message does
        sta ($7E)           ; ($7E3A) but keeping the saved $AF for `resume`
        inc more.w
        pla
        sta keepaf.w
        rts
@ctl:   jmp $7DE9
+       cmp #$F9
        bcs @word
        cmp #$80
        bcc @plain
        cmp #$A0
        bcc @lead
        cmp #$E0
        bcc @plain
@lead:  stz $7E4F           ; a Shift-JIS pair (text left in Japanese): its second byte may be F9/FA
        jsr PUT
        jsr STORED
@plain: jmp $7DE1           ; an ordinary character
@word:  sbc #$F9
        sta.w @page+1
        stz $7E4F           ; as $7DE1 does for a character
        jsr STORED
        sta.w @idx+1
        stz.w @k+1
@next:
@idx:   lda #$00
@page:  ldx #$00
@k:     ldy #$00
        jsr FAR6B
        bit.w getbyte
        cmp #$00
        beq @done
        jsr PUT
        inc.w @k+1
        bra @next
@done:  jmp $7DDA

dlg1:   ldx #$01
        stx dlgf.w
        jmp $7DCA
dlg2:   sty keepy.w         ; the printer's Y parameter
@again: stz dlgf.w          ; (another text copied while the printer waits must not stop early)
        smb3 $84
        ldy keepy.w
        lda more.w
        bne +
        jmp PRINT
+       jsr PRINT
        lda #$E5
        sta $7E
        lda #$30
        sta $7F
        lda #$01
        sta dlgf.w
        jsr resume
        bra @again
resume: lda keepaf.w        ; back into the copy loop, with the stack as $7DCA leaves it
        pha
        stz more.w
        lda #$0D            ; the line break the copy stopped on
        jmp $7DE9
more:   .db 0               ; the program runs from RAM: these bytes are the hook's own variables
dlgf:   .db 0
keepaf: .db 0
keepy:  .db 0
dict_end:

.BANK 3 SLOT 0              ; bank $6B
.ORGA $70C6                 ; free (FF) to the end of the bank
getbyte:                    ; A = word number, X = page, Y = position -> A = letter, 0 after the last
        pha
        txa
        asl a               ; two table pages (256 pointers) per dictionary page
        adc #>words
        sta.w @lo+2
        sta.w @hi+2
        pla
        asl a
        tax
        bcc +
        inc.w @lo+2
        inc.w @hi+2
+
@lo:    lda.w words,x
        sta.w @w+1
@hi:    lda.w words+1,x
        sta.w @w+2
@w:     lda $FFFF,y
        rts
getbyte_end:

.ORGA $7100
words:                      ; 2 x 256 pointers, then the 00-terminated words; filled by tools/patch_engine.py
        .DSB $F00, 1
words_end:
