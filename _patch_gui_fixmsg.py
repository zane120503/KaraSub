from pathlib import Path
p=Path('gui.py')
lines=p.read_text(encoding='utf-8').splitlines()
replacements = {
    'File audio không tồn tại': '            messagebox.showerror("Lỗi", f"File audio không tồn tại:\n{self.audio_path.get()}")',
    'File video không tồn tại': '            messagebox.showerror("Lỗi", f"File video không tồn tại:\n{self.video_path.get()}")',
    'File lyrics không tồn tại': '                    messagebox.showerror("Lỗi", f"File lyrics không tồn tại:\n{self.lyrics_path.get()}")',
    'File config không tồn tại': '            messagebox.showerror("Lỗi", f"File config không tồn tại:\n{self.config_path.get()}")'
}

i = 0
while i < len(lines):
    line = lines[i]
    for key,new_line in replacements.items():
        if key in line:
            lines[i] = new_line
            # remove next line if it is just the f-string continuation
            if i+1 < len(lines) and '{' in lines[i+1] and '}' in lines[i+1]:
                lines.pop(i+1)
            break
    else:
        i += 1
p.write_text('\n'.join(lines), encoding='utf-8')
