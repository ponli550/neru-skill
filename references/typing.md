# Typing code into nvim while the user watches

For a real edit use `Write` or `Edit`. Use this only when the user wants to watch the code appear, or hear it explained.

**tmux types, not neru.** neru `feed` goes to whatever window is in front, and its text has landed in another Claude
session. `tmux send-keys` goes to the pane you name, whatever the user clicks. macOS `say` does the voice, because
neru has none. Tell the user this plainly.

```sh
T=~/.claude/skills/neru/scripts/type_nvim.py
python3 -I $T                                               # list the panes running nvim
python3 -I $T --pane %12 "$DIR/code.py" /abs/new_file.py    # %12 is an example: use an id from the list
python3 -I $T --pane %12 "$DIR/code.py" /abs/new_file.py --narration "$DIR/talk.txt"
```

1. Write the finished code to a file in the scratchpad, and check that it runs.
2. List the panes. If there is more than one, ask which. Pane ids change, so never reuse an old one.
3. Tell the user not to type in that pane until it is done. Clicking elsewhere is fine.
4. Run it. `typed exactly` means the saved file equals the source. Do not judge by the pane or by OCR.

It opens a new tab in nvim and leaves it open. It never overwrites a file, and it stops if the pane leaves nvim, because
in a shell every typed line would run as a command. `:set paste` is on while typing and turned off afterwards.
Allow about 40 s for 1,000 characters. For anything over a minute, run it in the background.

## Voice

`talk.txt` says what to speak and when. `@5` starts the text below it when line 5 of the code begins:

```
@1
First we bring in struct, which turns numbers into raw bytes.
@5
This function packs the address in little endian order.
```

- Write full, friendly sentences. Spell out symbols, such as "open brace". One part per block of code.
- If the speech is longer than the block, typing waits for it before the next part.
- `--rate` 168 to 182 sounds natural.
- `say -v '?' | grep -iE 'enhanced|premium'` lists the good voices. On this Mac they are Aaron (Enhanced), the default,
  and Amira (Enhanced) for Malay. For more, the user downloads one in System Settings → Accessibility → Spoken Content →
  System Voice → Manage Voices. You cannot do that for them.
