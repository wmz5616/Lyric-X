# -*- coding: utf-8 -*-
import os
import time
import threading
import webview
from mutagen import File as MutagenFile
from api_fetchers import download_lrc
import re

SUPPORTED_EXTS = ['.mp3', '.flac', '.m4a', '.wav', '.ogg']

def get_audio_info(filepath):
    try:
        audio = MutagenFile(filepath)
        title = ""
        artist = ""
        if audio is not None and audio.tags is not None:
            if 'TIT2' in audio.tags:  # ID3v2
                title = str(audio.tags['TIT2'])
            elif 'title' in audio.tags:  # FLAC/Ogg/MP4
                title = str(audio.tags['title'][0])
            
            if 'TPE1' in audio.tags:
                artist = str(audio.tags['TPE1'])
            elif 'artist' in audio.tags:
                artist = str(audio.tags['artist'][0])
                
        if not title:
            basename = os.path.splitext(os.path.basename(filepath))[0]
            parts = basename.split(' - ')
            if len(parts) == 2:
                artist, title = parts[0].strip(), parts[1].strip()
            else:
                title = basename
                
        return title, artist
    except Exception as e:
        basename = os.path.splitext(os.path.basename(filepath))[0]
        return basename, ""

class Api:
    def __init__(self):
        self._window = None
        self.current_folder = ""
        self.music_files = []
        self.existing_files = []

    def set_window(self, window):
        self._window = window

    def log(self, message, msg_type='info'):
        if self._window:
            # Escape strings for JS
            safe_msg = message.replace("\\", "\\\\").replace("`", "\\`").replace("$", "\\$")
            self._window.evaluate_js(f"window.addLog(`{safe_msg}`, '{msg_type}');")

    def _get_music_files(self):
        music_files = []
        for root, dirs, files in os.walk(self.current_folder):
            for f in files:
                ext = os.path.splitext(f)[1].lower()
                if ext in SUPPORTED_EXTS:
                    music_files.append(os.path.join(root, f))
        return music_files

    def select_folder(self):
        if not self._window: return None
        result = self._window.create_file_dialog(webview.FOLDER_DIALOG)
        if result and len(result) > 0:
            self.current_folder = result[0]
            self.music_files = self._get_music_files()
            return {
                'path': self.current_folder,
                'count': len(self.music_files)
            }
        return None

    def execute_rename(self, fmt):
        def task():
            rename_count = 0
            def sanitize(name):
                return re.sub(r'[\\/*?:"<>|]', "", name)
                
            for mf in self.music_files:
                title, artist = get_audio_info(mf)
                if title and artist and not (title == os.path.splitext(os.path.basename(mf))[0] and artist == ""):
                    s_title = sanitize(title)
                    s_artist = sanitize(artist)
                    if fmt == "artist-title":
                        new_name = f"{s_artist} - {s_title}"
                    else:
                        new_name = f"{s_title} - {s_artist}"
                        
                    ext = os.path.splitext(mf)[1]
                    new_mf = os.path.join(os.path.dirname(mf), new_name + ext)
                    
                    if new_mf != mf:
                        original_new_mf = new_mf
                        counter = 1
                        while os.path.exists(new_mf) and new_mf.lower() != mf.lower():
                            new_mf = os.path.join(os.path.dirname(mf), f"{new_name} ({counter}){ext}")
                            counter += 1
                            
                        try:
                            os.rename(mf, new_mf)
                            old_lrc = os.path.splitext(mf)[0] + '.lrc'
                            new_lrc = os.path.splitext(new_mf)[0] + '.lrc'
                            if os.path.exists(old_lrc):
                                os.rename(old_lrc, new_lrc)
                            self.log(f"重命名: {os.path.basename(original_new_mf)}", 'success')
                            rename_count += 1
                        except Exception as ex:
                            self.log(f"重命名失败: {os.path.basename(mf)} ({ex})", 'error')
                            
            self.log(f"重命名完成！共调整了 {rename_count} 个文件。", 'success')
            self.music_files = self._get_music_files()
            
            if self._window:
                self._window.evaluate_js(f"window.onProcessComplete({str(len(self.existing_files) > 0).lower()})")
                
        threading.Thread(target=task, daemon=True).start()

    def start_download(self):
        def task():
            self.existing_files = []
            missing_lrc = []
            
            for mf in self.music_files:
                lrc_path = os.path.splitext(mf)[0] + '.lrc'
                if os.path.exists(lrc_path):
                    self.existing_files.append(mf)
                else:
                    missing_lrc.append(mf)
                    
            self.log(f"统计: {len(missing_lrc)} 缺歌词, {len(self.existing_files)} 已有歌词。", 'info')
            
            success_count = 0
            fail_count = 0
            log_file_path = os.path.join(self.current_folder, "失败清单.txt")
            
            if missing_lrc:
                with open(log_file_path, "w", encoding="utf-8") as log_file:
                    log_file.write(f"=== 自动化歌词匹配失败清单 ===\n")
                    log_file.write(f"执行时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                    log_file.write("-" * 40 + "\n\n")
            
            for mf in missing_lrc:
                title, artist = get_audio_info(mf)
                display_name = f"{artist} - {title}" if artist else title
                
                lrc_text, source, error_log = download_lrc(title, artist)
                
                if lrc_text:
                    lrc_path = os.path.splitext(mf)[0] + '.lrc'
                    try:
                        with open(lrc_path, 'w', encoding='utf-8') as f:
                            f.write(lrc_text)
                        self.log(f"[成功] {display_name} (来源: {source})", 'success')
                        success_count += 1
                    except Exception as ex:
                        self.log(f"[失败] {display_name} - 保存文件失败: {ex}", 'error')
                        fail_count += 1
                        with open(log_file_path, "a", encoding="utf-8") as log_file:
                            log_file.write(f"文件: {os.path.basename(mf)}\n原因: 保存文件失败 {ex}\n\n")
                else:
                    self.log(f"[未找到] {display_name}", 'error')
                    fail_count += 1
                    with open(log_file_path, "a", encoding="utf-8") as log_file:
                        log_file.write(f"文件: {os.path.basename(mf)}\n原因: {error_log}\n\n")
                
                time.sleep(1) # 防封IP延时
                
            self.log(f"批量下载完成！成功: {success_count} 首 | 失败: {fail_count} 首", 'success')
            if fail_count > 0:
                self.log(f"失败详情已记录至: 失败清单.txt", 'warning')
                
            if self._window:
                self._window.evaluate_js(f"window.onProcessComplete({str(len(self.existing_files) > 0).lower()})")
                
        threading.Thread(target=task, daemon=True).start()

    def get_existing_files(self):
        return [{"path": f, "name": os.path.basename(f)} for f in self.existing_files]

    def get_local_lyric(self, filepath):
        lrc_path = os.path.splitext(filepath)[0] + '.lrc'
        if os.path.exists(lrc_path):
            try:
                with open(lrc_path, 'r', encoding='utf-8', errors='ignore') as f:
                    return f.read()
            except:
                return "读取本地文件出错。"
        return "找不到本地文件！"

    def fetch_new_lyric(self, filepath):
        title, artist = get_audio_info(filepath)
        lrc_text, source, error_log = download_lrc(title, artist)
        if lrc_text:
            content = f"来源: {source}\n\n{lrc_text}"
            # Extract content from source
            # But the new lrc_text doesn't contain source tag, it's just raw lyric
            # We add it at top so user sees it.
            # Before saving, we will strip this top part, wait no, let's just pass pure text
            return {"success": True, "content": content, "pure": lrc_text}
        else:
            return {"success": False, "error": error_log}

    def replace_lyric(self, filepath, content):
        lrc_path = os.path.splitext(filepath)[0] + '.lrc'
        try:
            # Check if content has "来源: Source\n\n", strip it if so
            lines = content.split('\n')
            if len(lines) >= 3 and lines[0].startswith("来源:") and lines[1] == "":
                content = '\n'.join(lines[2:])
                
            with open(lrc_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        except Exception as e:
            print("Replace error:", e)
            return False

    def minimize_app(self):
        if self._window:
            self._window.minimize()
            
    def close_app(self):
        if self._window:
            self._window.destroy()

    def toggle_maximize(self):
        if self._window:
            self._window.toggle_fullscreen()

import ctypes

def apply_frameless_resize():
    # Wait a bit for the window to actually appear
    time.sleep(1)
    hwnd = ctypes.windll.user32.FindWindowW(None, 'LRC 歌词自动下载器')
    if hwnd:
        GWL_STYLE = -16
        WS_THICKFRAME = 0x00040000
        style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_STYLE)
        ctypes.windll.user32.SetWindowLongW(hwnd, GWL_STYLE, style | WS_THICKFRAME)
        print("WS_THICKFRAME applied to enable resizing!")

if __name__ == '__main__':
    api = Api()
    
    # We use Edge Chromium on Windows, and give it a transparent look if supported
    window = webview.create_window(
        'LRC 歌词自动下载器', 
        'web/index.html', 
        js_api=api,
        width=850, 
        height=700,
        background_color='#fdfbfb',
        resizable=True,
        frameless=True,
        easy_drag=False,
        transparent=False
    )
    api.set_window(window)
    threading.Thread(target=apply_frameless_resize, daemon=True).start()
    webview.start(debug=False)
