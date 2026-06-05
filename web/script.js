// ================= GSAP Animations Init =================
document.addEventListener("DOMContentLoaded", () => {
    // 1. App Initialization Stagger
    gsap.from(".gsap-stagger", {
        y: 40,
        opacity: 0,
        duration: 0.8,
        stagger: 0.15,
        ease: "power3.out",
        delay: 0.1
    });

    // 2. Button Micro-interactions
    const buttons = document.querySelectorAll('button:not(.title-btn)');
    buttons.forEach(btn => {
        btn.addEventListener('mousedown', () => {
            if (!btn.disabled) gsap.to(btn, { scale: 0.95, duration: 0.1 });
        });
        btn.addEventListener('mouseup', () => {
            if (!btn.disabled) gsap.to(btn, { scale: 1, duration: 0.4, ease: "back.out(2)" });
        });
        btn.addEventListener('mouseleave', () => {
            gsap.to(btn, { scale: 1, duration: 0.3 });
        });
    });
});

// ================= Logging Utility =================
function appendLog(message, type = 'info') {
    const list = document.getElementById('logList');
    const li = document.createElement('li');
    
    let icon = '';
    if (type === 'success') icon = '<ion-icon name="checkmark-circle-outline"></ion-icon> ';
    else if (type === 'error') icon = '<ion-icon name="close-circle-outline"></ion-icon> ';
    else if (type === 'warning') icon = '<ion-icon name="warning-outline"></ion-icon> ';
    else icon = '<ion-icon name="information-circle-outline"></ion-icon> ';

    li.innerHTML = `<span class="log-${type}" style="display:flex; align-items:center;">${icon} ${message}</span>`;
    list.appendChild(li);
    
    // GSAP Animate new log item
    gsap.from(li, { x: -20, opacity: 0, duration: 0.4, ease: "power2.out" });
    
    list.scrollTop = list.scrollHeight;
}

// ================= API & Core Logic =================
async function callApi(method, ...args) {
    if (window.pywebview && window.pywebview.api) {
        return await window.pywebview.api[method](...args);
    } else {
        appendLog(`[错误] Backend API not ready (called ${method})`, 'error');
        return null;
    }
}

// 1. 选择音乐目录
window.selectFolder = async () => {
    const result = await callApi('select_folder');
    if (result && result.path) {
        const pathDiv = document.getElementById('folderPath');
        pathDiv.innerText = result.path;
        pathDiv.classList.add('path-active');
        
        // GSAP highlight text
        gsap.from(pathDiv, { backgroundColor: "rgba(99, 102, 241, 0.4)", duration: 1 });
        
        document.getElementById('btnRename').disabled = false;
        document.getElementById('btnDownload').disabled = false;
        document.getElementById('btnCompare').disabled = true;
        
        document.getElementById('logList').innerHTML = ''; // Clear logs
        appendLog(`📁 已选择工作目录: ${result.path}`, 'success');
        appendLog(`🎵 共扫描到 ${result.count} 个支持的音乐文件。`, 'info');
    }
};

// 2. 重命名
window.executeRename = async () => {
    const format = document.querySelector('input[name="renameFmt"]:checked').value;
    document.getElementById('btnRename').disabled = true;
    document.getElementById('btnDownload').disabled = true;
    
    appendLog('🚀 开始智能重命名任务...', 'warning');
    await callApi('execute_rename', format);
};

// 3. 开始下载
window.startDownload = async () => {
    document.getElementById('btnRename').disabled = true;
    document.getElementById('btnDownload').disabled = true;
    document.getElementById('btnCompare').disabled = true;
    document.getElementById('loadingSpinner').style.display = 'block';
    
    appendLog('🚀 启动全自动歌词补全引擎...', 'warning');
    await callApi('start_download');
};

// Python 调用 JS 来更新 UI 状态
window.onProcessComplete = (hasExistingFiles) => {
    document.getElementById('loadingSpinner').style.display = 'none';
    document.getElementById('btnRename').disabled = false;
    document.getElementById('btnDownload').disabled = false;
    
    if (hasExistingFiles) {
        document.getElementById('btnCompare').disabled = false;
        // Pulse effect on compare button
        gsap.to('#btnCompare', { boxShadow: "0 0 15px rgba(192, 132, 252, 0.6)", yoyo: true, repeat: 3, duration: 0.4 });
    }
};

window.addLog = (msg, type) => {
    appendLog(msg, type);
};

// ================= Modal & Compare Logic =================
window.openCompare = async () => {
    const files = await callApi('get_existing_files');
    const select = document.getElementById('songSelect');
    select.innerHTML = '<option value="">请选择要检查的本地歌曲...</option>';
    
    if (files) {
        files.forEach(f => {
            const opt = document.createElement('option');
            opt.value = f.path;
            opt.textContent = f.name;
            select.appendChild(opt);
        });
    }
    
    document.getElementById('localText').value = '';
    document.getElementById('newText').value = '';
    document.getElementById('btnFetchNew').disabled = true;
    document.getElementById('btnReplace').disabled = true;
    
    // GSAP Modal Open Animation
    const modal = document.getElementById('compareModal');
    const content = modal.querySelector('.modal-content');
    
    modal.style.display = 'flex';
    gsap.to(modal, { opacity: 1, duration: 0.3 });
    gsap.fromTo(content, 
        { y: 60, scale: 0.9, opacity: 0 },
        { y: 0, scale: 1, opacity: 1, duration: 0.6, ease: "back.out(1.4)" }
    );
};

window.closeCompare = () => {
    const modal = document.getElementById('compareModal');
    const content = modal.querySelector('.modal-content');
    
    // GSAP Modal Close Animation
    gsap.to(content, { y: 40, scale: 0.95, opacity: 0, duration: 0.3, ease: "power2.in" });
    gsap.to(modal, { opacity: 0, duration: 0.3, delay: 0.1, onComplete: () => {
        modal.style.display = 'none';
    }});
};

window.onSongSelectChange = async () => {
    const val = document.getElementById('songSelect').value;
    if (!val) {
        document.getElementById('btnFetchNew').disabled = true;
        document.getElementById('localText').value = '';
        return;
    }
    
    document.getElementById('btnFetchNew').disabled = false;
    document.getElementById('btnReplace').disabled = true;
    document.getElementById('newText').value = '';
    
    const localContent = await callApi('get_local_lyric', val);
    document.getElementById('localText').value = localContent || '加载本地歌词失败。';
    
    // Animate local text box
    gsap.from('#localText', { opacity: 0, duration: 0.4 });
};

window.fetchNewLyric = async () => {
    const val = document.getElementById('songSelect').value;
    if (!val) return;
    
    document.getElementById('btnFetchNew').disabled = true;
    document.getElementById('newText').value = '☁️ 正在连接云端引擎抓取中...';
    
    const res = await callApi('fetch_new_lyric', val);
    document.getElementById('newText').value = res.content || `❌ 获取失败:\n${res.error}`;
    
    // Animate new text box
    gsap.from('#newText', { backgroundColor: "rgba(99, 102, 241, 0.2)", duration: 0.8 });
    
    if (res.success) {
        document.getElementById('btnReplace').disabled = false;
        gsap.from('#btnReplace', { scale: 0.9, opacity: 0, duration: 0.4, ease: "back.out(1.5)" });
    }
    document.getElementById('btnFetchNew').disabled = false;
};

window.replaceLyric = async () => {
    const val = document.getElementById('songSelect').value;
    const content = document.getElementById('newText').value;
    if (!val || !content) return;
    
    const success = await callApi('replace_lyric', val, content);
    if (success) {
        document.getElementById('localText').value = content;
        
        // Success animation
        gsap.to('#localText', { backgroundColor: "rgba(52, 211, 153, 0.2)", duration: 0.4, yoyo: true, repeat: 1 });
        
        document.getElementById('btnReplace').disabled = true;
        appendLog("✅ 本地歌词文件已成功更新！", "success");
    } else {
        alert("❌ 覆盖文件时发生错误！");
    }
};

// ================= Window Controls =================
window.minimizeApp = () => callApi('minimize_app');
window.closeApp = () => callApi('close_app');
window.toggleMaximizeApp = () => callApi('toggle_maximize');
