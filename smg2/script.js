
// 全局变量
let currentImage = null;
let editCanvas = null;
let editCtx = null;
let originalImageData = null;
let articleImages = []; // 存储文章生成的图片
let currentSearchResults = null; // 当前搜索结果
let currentPage = 1; // 当前页码
let currentQuery = ''; // 当前搜索关键词

// DOM元素
const chatMessages = document.getElementById('chatMessages');
const messageInput = document.getElementById('messageInput');
const sendBtn = document.getElementById('sendBtn');
const uploadBtn = document.getElementById('uploadBtn');
const imageInput = document.getElementById('imageInput');
const taskType = document.getElementById('taskType');
const loadingOverlay = document.getElementById('loadingOverlay');

// 图片搜索相关元素
const searchInput = document.getElementById('searchInput');
const searchBtn = document.getElementById('searchBtn');
const searchResults = document.getElementById('searchResults');
const imagesGrid = document.getElementById('imagesGrid');
const pagination = document.getElementById('pagination');
const resultsTitle = document.getElementById('resultsTitle');

// 模态框元素
const imageModal = document.getElementById('imageModal');
const modalImage = document.getElementById('modalImage');
const modalImageTitle = document.getElementById('modalImageTitle');
const modalImageInfo = document.getElementById('modalImageInfo');
const modalClose = document.getElementById('modalClose');
const downloadModalImage = document.getElementById('downloadModalImage');
const useInArticle = document.getElementById('useInArticle');

// 初始化应用
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
    setupEventListeners();
    setupArticleGenerationListeners(); // 确保事件绑定
    loadSettings();
});

// 初始化应用
function initializeApp() {
    // 设置画布
    editCanvas = document.getElementById('editCanvas');
    if (editCanvas) {
        editCtx = editCanvas.getContext('2d');
    }
    
    // 检查本地存储的设置
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'dark') {
        document.body.classList.add('dark-theme');
        const themeSelect = document.getElementById('theme');
        if (themeSelect) {
            themeSelect.value = 'dark';
        }
    }
    
    // 初始化全局变量
    window.articleImages = [];
    
    // 确保所有tab都正确初始化
    console.log('初始化应用完成');
}

// 设置事件监听器
function setupEventListeners() {
    // 侧边栏菜单切换
    document.querySelectorAll('.menu-item').forEach(item => {
        item.addEventListener('click', function() {
            console.log('点击tab:', this.dataset.tab);
            switchTab(this.dataset.tab);
        });
    });

    // 新建对话
    const newChatBtn = document.querySelector('.new-chat-btn');
    if (newChatBtn) {
        newChatBtn.addEventListener('click', newChat);
    }

    // 聊天功能
    if (sendBtn && messageInput) {
        sendBtn.addEventListener('click', sendMessage);
        messageInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
            }
        });
    }

    // 聊天tab图片上传
    const chatImageInput = document.getElementById('chatImageInput');
    if (uploadBtn && chatImageInput) {
        uploadBtn.addEventListener('click', () => chatImageInput.click());
        chatImageInput.addEventListener('change', handleImageUpload);
    }

    // 文章生成tab图片上传
    const articleImageInput = document.getElementById('articleImageInput');
    if (articleImageInput) {
        articleImageInput.addEventListener('change', function(event) {
            const file = event.target.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    // 存储图片到全局数组
                    window.articleImages = window.articleImages || [];
                    window.articleImages.push({ name: file.name, data: e.target.result });
                    // 显示文件名
                    const fileNameSpan = document.getElementById('articleImageFileName');
                    if (fileNameSpan) {
                        fileNameSpan.textContent = file.name;
                        fileNameSpan.style.display = 'inline-block';
                    }
                };
                reader.readAsDataURL(file);
            }
        });
    }

    // 初始化各个功能模块
    setupImageSearchListeners();
    setupImageEditListeners();
    setupSettingsListeners();
    // setupArticleGenerationListeners(); // 移到DOMContentLoaded，避免重复绑定
    setupModalListeners();
    setupArticleManageTab();
    setupRecommendTab();

    // 自动激活第一个tab（如chat）
    const firstTab = document.querySelector('.menu-item');
    if (firstTab && firstTab.dataset.tab) {
        switchTab(firstTab.dataset.tab);
    }
    console.log('所有事件监听器设置完成');
}

// 修复后的切换标签页函数
function switchTab(tab) {
    console.log('切换到tab:', tab);

    // 移除所有菜单项的active类
    document.querySelectorAll('.menu-item').forEach(item => {
        item.classList.remove('active');
        if (item.dataset.tab === tab) {
            item.classList.add('active');
        }
    });

    // 隐藏所有tab内容
    document.querySelectorAll('.tab-content').forEach(tc => {
        tc.classList.remove('active');
    });

    // 显示对应的tab内容
    let tabId = '';
    switch(tab) {
        case 'chat':
            tabId = 'chat-tab';
            break;
        case 'image-search':
            tabId = 'image-search-tab';
            break;
        case 'image-edit':
            tabId = 'image-edit-tab';
            break;
        case 'article-generation':
            tabId = 'article-generation-tab';
            break;
        case 'recommend':
            tabId = 'recommend-tab';
            break;
        case 'settings':
            tabId = 'settings-tab';
            break;
        case 'article-manage':
            tabId = 'article-manage-tab';
            break;
        default:
            console.error('未知的tab:', tab);
            return;
    }

    const targetTab = document.getElementById(tabId);
    if (targetTab) {
        targetTab.classList.add('active');
        console.log('成功激活tab:', tabId);
        // 特定tab的初始化逻辑
        if (tab === 'article-manage') {
            setTimeout(() => {
                if (typeof window.loadArticles === 'function') {
                    window.loadArticles();
                }
            }, 100);
        }
        // 派发tabChanged事件，供推荐tab等监听
        const event = new CustomEvent('tabChanged', { detail: tab });
        document.dispatchEvent(event);
    } else {
        console.error('找不到tab元素:', tabId);
    }
}

// 设置图片搜索监听器
function setupImageSearchListeners() {
    // 搜索按钮
    if (searchBtn) {
        searchBtn.addEventListener('click', performImageSearch);
    }
    
    // 搜索输入框回车
    if (searchInput) {
        searchInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                performImageSearch();
            }
        });
    }
}

// 执行图片搜索
async function performImageSearch() {
    if (!searchInput) return;
    
    const query = searchInput.value.trim();
    const perPage = 20; // 默认每页20张图片
    
    if (!query) {
        alert('请输入搜索关键词');
        return;
    }
    
    currentQuery = query;
    currentPage = 1;
    
    showLoading();
    
    try {
        const response = await fetch('/api/search-images', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                query: query,
                page: currentPage,
                per_page: perPage
            })
        });

        const data = await response.json();
        
        if (data.success) {
            currentSearchResults = data;
            displaySearchResults(data);
        } else {
            alert(`搜索失败：${data.error}`);
        }
    } catch (error) {
        console.error('图片搜索错误:', error);
        alert('搜索时出现网络错误，请检查后端服务是否正常运行。');
    } finally {
        hideLoading();
    }
}

// 显示搜索结果
function displaySearchResults(data) {
    if (!searchResults || !resultsTitle || !imagesGrid) return;
    
    // 显示结果区域
    searchResults.style.display = 'block';
    
    // 更新标题
    resultsTitle.textContent = `"${data.query}" 的搜索结果 (共 ${data.total} 张)`;
    
    // 清空并填充图片网格
    imagesGrid.innerHTML = '';
    
    data.images.forEach((image, index) => {
        const imageCard = document.createElement('div');
        imageCard.className = 'image-card';
        imageCard.innerHTML = `
            <div class="image-wrapper">
                <img src="${image.urls.small}" alt="${image.description}" loading="lazy">
                <div class="image-overlay">
                    <button class="image-action-btn" onclick="previewImage('${image.id}')">
                        <i class="fas fa-eye"></i>
                    </button>

                    
                    <button class="image-action-btn" onclick="downloadImage('${image.id}')">
                        <i class="fas fa-download"></i>
                    </button>
                    <button class="image-action-btn" onclick="addToArticle('${image.id}')">
                        <i class="fas fa-plus"></i>
                    </button>
                </div>
            </div>
            <div class="image-info">
                <p class="image-description">${image.description || '无描述'}</p>
                <p class="image-author">摄影师: ${image.user.name}</p>
            </div>
        `;
        
        imagesGrid.appendChild(imageCard);
    });
    
    // 更新分页
    updatePagination(data);
}

// 更新分页
function updatePagination(data) {
    if (!pagination) return;
    
    pagination.innerHTML = '';
    
    const totalPages = data.total_pages;
    const currentPage = data.current_page;
    
    // 上一页按钮
    if (currentPage > 1) {
        const prevBtn = document.createElement('button');
        prevBtn.className = 'pagination-btn';
        prevBtn.innerHTML = '<i class="fas fa-chevron-left"></i>';
        prevBtn.onclick = () => loadPage(currentPage - 1);
        pagination.appendChild(prevBtn);
    }
    
    // 页码按钮
    const startPage = Math.max(1, currentPage - 2);
    const endPage = Math.min(totalPages, currentPage + 2);
    
    for (let i = startPage; i <= endPage; i++) {
        const pageBtn = document.createElement('button');
        pageBtn.className = `pagination-btn ${i === currentPage ? 'active' : ''}`;
        pageBtn.textContent = i;
        pageBtn.onclick = () => loadPage(i);
        pagination.appendChild(pageBtn);
    }
    
    // 下一页按钮
    if (currentPage < totalPages) {
        const nextBtn = document.createElement('button');
        nextBtn.className = 'pagination-btn';
        nextBtn.innerHTML = '<i class="fas fa-chevron-right"></i>';
        nextBtn.onclick = () => loadPage(currentPage + 1);
        pagination.appendChild(nextBtn);
    }
}

// 加载指定页面
async function loadPage(page) {
    currentPage = page;
    const perPage = 20; // 默认每页20张图片
    
    showLoading();
    
    try {
        const response = await fetch('/api/search-images', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                query: currentQuery,
                page: page,
                per_page: perPage
            })
        });

        const data = await response.json();
        
        if (data.success) {
            currentSearchResults = data;
            displaySearchResults(data);
        } else {
            alert(`加载失败：${data.error}`);
        }
    } catch (error) {
        console.error('加载页面错误:', error);
        alert('加载时出现网络错误。');
    } finally {
        hideLoading();
    }
}

// 预览图片
function previewImage(imageId) {
    const image = findImageById(imageId);
    if (!image || !modalImage || !modalImageTitle || !modalImageInfo || !imageModal) return;
    
    modalImage.src = image.urls.regular;
    modalImageTitle.textContent = image.description || '图片预览';
    modalImageInfo.innerHTML = `
        <strong>摄影师:</strong> ${image.user.name}<br>
        <strong>来源:</strong> <a href="${image.html_url}" target="_blank">Pixabay</a>
    `;
    
    // 设置模态框按钮的数据
    if (downloadModalImage) downloadModalImage.dataset.imageId = imageId;
    if (useInArticle) useInArticle.dataset.imageId = imageId;
    
    imageModal.style.display = 'flex';
}

// 下载图片
async function downloadImage(imageId) {
    const image = findImageById(imageId);
    if (!image) return;
    
    showLoading();
    
    try {
        const response = await fetch('/api/download-image', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                image_url: image.urls.regular,
                image_id: imageId
            })
        });

        const data = await response.json();
        
        if (data.success) {
            // 创建下载链接
            const link = document.createElement('a');
            link.href = data.url;
            link.download = data.filename;
            link.click();
            
            alert('图片下载成功！');
        } else {
            alert(`下载失败：${data.error}`);
        }
    } catch (error) {
        console.error('下载图片错误:', error);
        alert('下载时出现网络错误。');
    } finally {
        hideLoading();
    }
}

// 添加到文章
async function addToArticle(imageId) {
    const image = findImageById(imageId);
    if (!image) return;
    
    try {
        // 下载图片到本地
        const response = await fetch(image.urls.regular);
        const blob = await response.blob();
        
        // 转换为base64
        const reader = new FileReader();
        reader.onload = function(e) {
            const imageData = e.target.result;
            window.articleImages.push(imageData);
            
            // 更新文章生成界面的图片预览
            updateArticleImagesPreview();
            
            // 切换到文章生成标签页
            switchTab('article-generation');
            
            alert('图片已添加到文章生成器！');
        };
        reader.readAsDataURL(blob);
        
    } catch (error) {
        console.error('添加图片到文章错误:', error);
        alert('添加图片失败。');
    }
}

// 更新文章图片预览
function updateArticleImagesPreview() {
    const uploadedImages = document.getElementById('uploadedImages');
    if (!uploadedImages) return;
    
    uploadedImages.innerHTML = '';
    
    window.articleImages.forEach((imageData, i) => {
        const imageDiv = document.createElement('div');
        imageDiv.className = 'uploaded-image';
        imageDiv.innerHTML = `
            <img src="${imageData}" alt="上传的图片">
            <button class="remove-image" onclick="removeArticleImage(${i})">
                <i class="fas fa-times"></i>
            </button>
        `;
        uploadedImages.appendChild(imageDiv);
    });
}

// 根据ID查找图片
function findImageById(imageId) {
    if (!currentSearchResults || !currentSearchResults.images) return null;
    return currentSearchResults.images.find(img => img.id === imageId);
}

// 设置模态框监听器
function setupModalListeners() {
    // 关闭模态框
    if (modalClose) {
        modalClose.addEventListener('click', closeModal);
    }
    
    // 点击背景关闭模态框
    if (imageModal) {
        imageModal.addEventListener('click', function(e) {
            if (e.target === imageModal) {
                closeModal();
            }
        });
    }
    
    // 下载按钮
    if (downloadModalImage) {
        downloadModalImage.addEventListener('click', function() {
            const imageId = this.dataset.imageId;
            if (imageId) {
                downloadImage(imageId);
                closeModal();
            }
        });
    }
    
    // 用于文章按钮
    if (useInArticle) {
        useInArticle.addEventListener('click', function() {
            const imageId = this.dataset.imageId;
            if (imageId) {
                addToArticle(imageId);
                closeModal();
            }
        });
    }
}

// 关闭模态框
function closeModal() {
    if (imageModal) {
        imageModal.style.display = 'none';
    }
}

// 新建对话
function newChat() {
    if (!chatMessages) return;
    
    chatMessages.innerHTML = `
        <div class="message assistant">
            <div class="message-avatar">
                <i class="fas fa-robot"></i>
            </div>
            <div class="message-content">
                <p>您好！我是AI图文处理助手。我可以帮您：</p>
                <ul>
                    <li>🎨 <strong>文生图</strong>：输入文字描述，我来生成配图（使用DALL-E）</li>
                    <li>✨ <strong>图像编辑</strong>：使用DALL-E进行高级图像修改</li>
                    <li>🔍 <strong>图片搜索</strong>：搜索高质量的免费图片（使用Pixabay）</li>
                </ul>
                <p>请输入您的需求开始吧！</p>
            </div>
        </div>
    `;
    if (messageInput) messageInput.value = '';
    currentImage = null;
}

// 处理图片上传（智能对话系统专用，上传后显示文件名）
function handleImageUpload(event) {
    const file = event.target.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = function(e) {
            currentImage = e.target.result;
            // 显示文件名
            const fileNameSpan = document.getElementById('chatImageFileName');
            if (fileNameSpan) {
                fileNameSpan.textContent = file.name;
                fileNameSpan.style.display = 'inline-block';
            }
        };
        reader.readAsDataURL(file);
    }
}

// 发送消息（智能对话系统专用，支持文本+图片）
function sendMessage() {
    if (!messageInput) return;
    
    const message = messageInput.value.trim();
    if (!message && !currentImage) {
        alert('请输入消息或上传图片');
        return;
    }
    // 用户消息展示
    let userMsgHtml = '';
    if (message) userMsgHtml += `<p>${message}</p>`;
    if (currentImage) userMsgHtml += `<img src="${currentImage}" alt="上传的图片" class="message-image">`;
    addMessage('user', userMsgHtml);
    // 清空输入
    messageInput.value = '';
    // 清空图片和文件名显示
    const fileNameSpan = document.getElementById('chatImageFileName');
    if (fileNameSpan) {
        fileNameSpan.textContent = '';
        fileNameSpan.style.display = 'none';
    }
    const imageToSend = currentImage;
    currentImage = null;
    // 显示加载状态
    showLoading();
    // 只走RAG问答接口
    fetch('/api/agent-chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            message: message,
            image: imageToSend // null 或 base64
        })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success && data.reply) {
            addMessage('assistant', data.reply);
        } else {
            addMessage('assistant', data.error || 'AI服务异常');
        }
    })
    .catch(err => {
        addMessage('assistant', '网络错误：' + err.message);
    })
    .finally(() => {
        hideLoading();
    });
}

// 添加消息到聊天界面
function addMessage(sender, content) {
    if (!chatMessages) return;
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}`;
    
    const avatar = sender === 'user' ? '<i class="fas fa-user"></i>' : '<i class="fas fa-robot"></i>';
    
    messageDiv.innerHTML = `
        <div class="message-avatar">
            ${avatar}
        </div>
        <div class="message-content">
            ${content}
        </div>
    `;
    
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// 显示加载状态
function showLoading() {
    if (loadingOverlay) {
        loadingOverlay.style.display = 'flex';
    }
    if (sendBtn) {
        sendBtn.disabled = true;
    }
}

// 隐藏加载状态
function hideLoading() {
    if (loadingOverlay) {
        loadingOverlay.style.display = 'none';
    }
    if (sendBtn) {
        sendBtn.disabled = false;
    }
}

// 设置图像编辑监听器
function setupImageEditListeners() {
    const editUploadArea = document.getElementById('editUploadArea');
    const editImageInput = document.getElementById('editImageInput');
    const editControls = document.getElementById('editControls');
    const imagePreview = document.getElementById('imagePreview');
    
    const brightnessSlider = document.getElementById('brightnessSlider');
    const contrastSlider = document.getElementById('contrastSlider');
    const saturationSlider = document.getElementById('saturationSlider');
    
    const brightnessValue = document.getElementById('brightnessValue');
    const contrastValue = document.getElementById('contrastValue');
    const saturationValue = document.getElementById('saturationValue');
    
    const resetBtn = document.getElementById('resetBtn');
    const downloadBtn = document.getElementById('downloadBtn');
    const aiEditBtn = document.getElementById('aiEditBtn');
    const editPromptInput = document.getElementById('editPrompt');

    if (!editUploadArea || !editImageInput) return;

    // 上传区域点击
    editUploadArea.addEventListener('click', () => editImageInput.click());
    
    // 拖拽上传
    editUploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        editUploadArea.style.borderColor = '#3498db';
    });
    
    editUploadArea.addEventListener('dragleave', () => {
        editUploadArea.style.borderColor = '#dee2e6';
    });
    
    editUploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        editUploadArea.style.borderColor = '#dee2e6';
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleEditImageUpload(files[0]);
        }
    });

    // 文件选择
    editImageInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleEditImageUpload(e.target.files[0]);
        }
    });

    // 滑块事件
    if (brightnessSlider) brightnessSlider.addEventListener('input', updateImageFilters);
    if (contrastSlider) contrastSlider.addEventListener('input', updateImageFilters);
    if (saturationSlider) saturationSlider.addEventListener('input', updateImageFilters);

    // 实时更新数值显示
    if (brightnessSlider && brightnessValue) {
        brightnessSlider.addEventListener('input', () => {
            brightnessValue.textContent = brightnessSlider.value + '%';
        });
    }
    if (contrastSlider && contrastValue) {
        contrastSlider.addEventListener('input', () => {
            contrastValue.textContent = contrastSlider.value + '%';
        });
    }
    if (saturationSlider && saturationValue) {
        saturationSlider.addEventListener('input', () => {
            saturationValue.textContent = saturationSlider.value + '%';
        });
    }

    // 重置按钮
    if (resetBtn) resetBtn.addEventListener('click', resetImageFilters);

    // 下载按钮
    if (downloadBtn) downloadBtn.addEventListener('click', downloadEditedImage);

    // 超分图像处理按钮
    if (aiEditBtn) {
        aiEditBtn.addEventListener('click', async function() {
            // 获取当前图片
            if (!editCanvas) {
                alert('请先上传图片');
                return;
            }
            // 获取图片base64
            const imageData = editCanvas.toDataURL('image/png');
            showLoading();
            try {
                const res = await fetch('/api/edit-image', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ image: imageData, prompt: '' })
                });
                const data = await res.json();
                if (data.success && data.processed_image_url) {
                    // 显示AI编辑后的图片
                    const imagePreview = document.getElementById('imagePreview');
                    if (imagePreview) {
                        imagePreview.style.display = 'block';
                        imagePreview.innerHTML = `<img src="${data.processed_image_url}" alt="AI编辑后图片" style="max-width:100%;border-radius:8px;box-shadow:0 4px 8px rgba(0,0,0,0.1);margin:20px 0;">`;
                    }
                } else {
                    alert('超分图像处理失败：' + (data.error || '未知错误'));
                }
            } catch (e) {
                alert('超分图像处理请求失败：' + e.message);
            } finally {
                hideLoading();
            }
        });
    }
}

// 处理编辑图片上传
function handleEditImageUpload(file) {
    if (!file.type.startsWith('image/')) {
        alert('请选择图片文件');
        return;
    }

    const reader = new FileReader();
    reader.onload = function(e) {
        const img = new Image();
        img.onload = function() {
            // 设置画布尺寸
            const maxWidth = 600;
            const maxHeight = 400;
            let { width, height } = img;

            if (width > maxWidth || height > maxHeight) {
                const ratio = Math.min(maxWidth / width, maxHeight / height);
                width *= ratio;
                height *= ratio;
            }

            if (editCanvas && editCtx) {
                editCanvas.width = width;
                editCanvas.height = height;

                // 绘制原始图片
                editCtx.drawImage(img, 0, 0, width, height);
                originalImageData = editCtx.getImageData(0, 0, width, height);

                // 显示控制面板和预览
                const editControls = document.getElementById('editControls');
                const imagePreview = document.getElementById('imagePreview');
                const editUploadArea = document.getElementById('editUploadArea');
                
                if (editControls) editControls.style.display = 'block';
                if (imagePreview) imagePreview.style.display = 'flex';
                if (editUploadArea) editUploadArea.style.display = 'none';
            }
        };
        img.src = e.target.result;
    };
    reader.readAsDataURL(file);
}

// 更新图像滤镜
function updateImageFilters() {
    if (!originalImageData || !editCtx || !editCanvas) return;

    const brightnessSlider = document.getElementById('brightnessSlider');
    const contrastSlider = document.getElementById('contrastSlider');
    const saturationSlider = document.getElementById('saturationSlider');

    const brightness = brightnessSlider ? brightnessSlider.value / 100 : 1;
    const contrast = contrastSlider ? contrastSlider.value / 100 : 1;
    const saturation = saturationSlider ? saturationSlider.value / 100 : 1;

    // 重新绘制原始图片
    editCtx.putImageData(originalImageData, 0, 0);

    // 应用滤镜
    editCtx.filter = `brightness(${brightness}) contrast(${contrast}) saturate(${saturation})`;
    editCtx.drawImage(editCanvas, 0, 0);
    editCtx.filter = 'none';
}

// 重置图像滤镜
function resetImageFilters() {
    const brightnessSlider = document.getElementById('brightnessSlider');
    const contrastSlider = document.getElementById('contrastSlider');
    const saturationSlider = document.getElementById('saturationSlider');
    const brightnessValue = document.getElementById('brightnessValue');
    const contrastValue = document.getElementById('contrastValue');
    const saturationValue = document.getElementById('saturationValue');

    if (brightnessSlider) brightnessSlider.value = 100;
    if (contrastSlider) contrastSlider.value = 100;
    if (saturationSlider) saturationSlider.value = 100;
    
    if (brightnessValue) brightnessValue.textContent = '100%';
    if (contrastValue) contrastValue.textContent = '100%';
    if (saturationValue) saturationValue.textContent = '100%';

    if (originalImageData && editCtx) {
        editCtx.putImageData(originalImageData, 0, 0);
    }
}

// 下载编辑后的图片
function downloadEditedImage() {
    if (!editCanvas) return;

    const link = document.createElement('a');
    link.download = 'edited-image.png';
    link.href = editCanvas.toDataURL();
    link.click();
}

// 设置功能监听器
function setupSettingsListeners() {
    const saveSettingsBtn = document.getElementById('saveSettings');
    const themeSelect = document.getElementById('theme');

    // 保存设置
    if (saveSettingsBtn) {
        saveSettingsBtn.addEventListener('click', saveSettings);
    }

    // 主题切换
    if (themeSelect) {
        themeSelect.addEventListener('change', function() {
            const theme = this.value;
            if (theme === 'dark') {
                document.body.classList.add('dark-theme');
            } else {
                document.body.classList.remove('dark-theme');
            }
            localStorage.setItem('theme', theme);
        });
    }
}

// 保存设置
function saveSettings() {
    const openaiKey = document.getElementById('openaiKey');
    const unsplashKey = document.getElementById('unsplashKey');
    const theme = document.getElementById('theme');

    // 保存到本地存储
    if (openaiKey) localStorage.setItem('openaiKey', openaiKey.value);
    if (unsplashKey) localStorage.setItem('unsplashKey', unsplashKey.value);
    if (theme) localStorage.setItem('theme', theme.value);

    alert('设置已保存！');
}

// 加载设置
function loadSettings() {
    const openaiKey = localStorage.getItem('openaiKey');
    const unsplashKey = localStorage.getItem('unsplashKey');
    const theme = localStorage.getItem('theme');

    const openaiKeyInput = document.getElementById('openaiKey');
    const unsplashKeyInput = document.getElementById('unsplashKey');
    const themeSelect = document.getElementById('theme');

    if (openaiKey && openaiKeyInput) openaiKeyInput.value = openaiKey;
    if (unsplashKey && unsplashKeyInput) unsplashKeyInput.value = unsplashKey;
    if (theme && themeSelect) themeSelect.value = theme;
    
    // 加载文章偏好设置
    loadArticlePreferences();
}

// 设置文章生成功能
function setupArticleGenerationListeners() {
    const articleImageUpload = document.getElementById('articleImageUpload');
    const articleImageInput = document.getElementById('articleImageInput');
    const uploadedImages = document.getElementById('uploadedImages');
    const generateArticleBtn = document.getElementById('generateArticleBtn');
    const clearArticleBtn = document.getElementById('clearArticleBtn');
    const copyArticleBtn = document.getElementById('copyArticleBtn');
    const downloadArticleBtn = document.getElementById('downloadArticleBtn');
    const downloadArticleZipBtn = document.getElementById('downloadArticleZipBtn');

    // 图片上传区域点击
    if (articleImageUpload && articleImageInput) {
        articleImageUpload.addEventListener('click', () => articleImageInput.click());
    }

    // 拖拽上传
    if (articleImageUpload) {
        articleImageUpload.addEventListener('dragover', (e) => {
            e.preventDefault();
            articleImageUpload.style.borderColor = '#3498db';
        });
        articleImageUpload.addEventListener('dragleave', () => {
            articleImageUpload.style.borderColor = '#dee2e6';
        });
        articleImageUpload.addEventListener('drop', (e) => {
            e.preventDefault();
            articleImageUpload.style.borderColor = '#dee2e6';
            const files = e.dataTransfer.files;
            handleArticleImagesUpload(files);
        });
    }

    // 文件选择
    if (articleImageInput) {
        articleImageInput.addEventListener('change', (e) => {
            handleArticleImagesUpload(e.target.files);
        });
    }

    // 生成文章按钮
    if (generateArticleBtn) generateArticleBtn.addEventListener('click', generateArticle);

    // 清空内容按钮
    if (clearArticleBtn) clearArticleBtn.addEventListener('click', clearArticleContent);

    // 复制文章按钮
    if (copyArticleBtn) copyArticleBtn.addEventListener('click', copyArticleToClipboard);

    // 下载HTML按钮
    if (downloadArticleBtn) downloadArticleBtn.addEventListener('click', downloadArticleHTML);
    // 新增：下载ZIP按钮
    if (downloadArticleZipBtn) downloadArticleZipBtn.addEventListener('click', downloadArticleZip);
}

// 处理文章图片上传
function handleArticleImagesUpload(files) {
    const uploadedImages = document.getElementById('uploadedImages');
    if (!uploadedImages) return;
    
    Array.from(files).forEach((file, index) => {
        if (!file.type.startsWith('image/')) {
            alert('请选择图片文件');
            return;
        }

        const reader = new FileReader();
        reader.onload = function(e) {
            const imageData = e.target.result;
            window.articleImages.push(imageData);

            // 创建预览元素
            const imageDiv = document.createElement('div');
            imageDiv.className = 'uploaded-image';
            imageDiv.innerHTML = `
                <img src="${imageData}" alt="上传的图片">
                <button class="remove-image" onclick="removeArticleImage(${window.articleImages.length - 1})">
                    <i class="fas fa-times"></i>
                </button>
            `;

            uploadedImages.appendChild(imageDiv);
        };
        reader.readAsDataURL(file);
    });
}

// 移除文章图片
function removeArticleImage(index) {
    window.articleImages.splice(index, 1);
    updateArticleImagesPreview();
}

// 生成文章
async function generateArticle() {
    const textContent = document.getElementById('textContent');
    const requirements = document.getElementById('articleRequirements');
    
    if (!textContent || !requirements) return;
    
    const textContentValue = textContent.value.trim();
    const requirementsValue = requirements.value.trim();
    
    // 获取配置选项
    const wordCount = document.getElementById('wordCount');
    const articleStyle = document.getElementById('articleStyle');
    const topicTag = document.getElementById('topicTag');
    const imageSource = document.getElementById('imageSource');
    
    if (!textContentValue && !requirementsValue) {
        alert('请至少填写文字资料或文章要求');
        return;
    }

    // 保存用户偏好设置
    saveArticlePreferences({
        wordCount: wordCount ? wordCount.value : '',
        articleStyle: articleStyle ? articleStyle.value : '',
        topicTag: topicTag ? topicTag.value : '',
        imageSource: imageSource ? imageSource.value : ''
    });

    showLoading();
    
    try {
        const response = await fetch('/api/generate-article', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                text_content: textContentValue,
                requirements: requirementsValue,
                images: window.articleImages || [],
                config: {
                    word_count: wordCount ? wordCount.value : '',
                    article_style: articleStyle ? articleStyle.value : '',
                    topic_tag: topicTag ? topicTag.value : '',
                    image_source: imageSource ? imageSource.value : ''
                }
            })
        });

        const data = await response.json();
        
        if (data.success) {
            // 显示生成的文章
            const articleOutput = document.getElementById('articleOutput');
            const articlePreview = document.getElementById('articlePreview');
            const articleContainer = document.querySelector('.article-container');
            
            if (articleContainer) articleContainer.classList.add('wide');
            if (articlePreview) articlePreview.innerHTML = data.article_html;
            if (articleOutput) articleOutput.style.display = 'block';
            
            // 存储文章数据供下载使用
            window.currentArticleHTML = data.article_html;
            window.currentArticleText = data.article_text;
        } else {
            alert(`生成文章失败：${data.error}`);
        }
    } catch (error) {
        console.error('生成文章错误:', error);
        alert('生成文章时出现网络错误，请检查后端服务是否正常运行。');
    } finally {
        hideLoading();
    }
}

// 清空文章内容
function clearArticleContent() {
    const textContent = document.getElementById('textContent');
    const articleRequirements = document.getElementById('articleRequirements');
    const uploadedImages = document.getElementById('uploadedImages');
    const articleOutput = document.getElementById('articleOutput');
    
    if (textContent) textContent.value = '';
    if (articleRequirements) articleRequirements.value = '';
    if (uploadedImages) uploadedImages.innerHTML = '';
    if (articleOutput) articleOutput.style.display = 'none';
    
    window.articleImages = [];
    
    const articleContainer = document.querySelector('.article-container');
    if (articleContainer) articleContainer.classList.remove('wide');
}

// 复制文章到剪贴板
async function copyArticleToClipboard() {
    if (!window.currentArticleText) {
        alert('没有可复制的文章内容');
        return;
    }

    try {
        await navigator.clipboard.writeText(window.currentArticleText);
        alert('文章内容已复制到剪贴板');
    } catch (error) {
        console.error('复制失败:', error);
        alert('复制失败，请手动选择文本复制');
    }
}

// 下载文章HTML
function downloadArticleHTML() {
    if (!window.currentArticleHTML) {
        alert('没有可下载的文章内容');
        return;
    }

    const blob = new Blob([window.currentArticleHTML], { type: 'text/html;charset=utf-8' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = `article_${new Date().getTime()}.html`;
    link.click();
    URL.revokeObjectURL(link.href);
}

// 新增：下载文章ZIP包
async function downloadArticleZip() {
    // 收集当前输入参数，与generateArticle一致
    const textContent = document.getElementById('textContent');
    const requirements = document.getElementById('articleRequirements');
    const wordCount = document.getElementById('wordCount');
    const articleStyle = document.getElementById('articleStyle');
    const topicTag = document.getElementById('topicTag');
    const imageSource = document.getElementById('imageSource');
    
    if (!textContent || !requirements) return;
    
    const textContentValue = textContent.value.trim();
    const requirementsValue = requirements.value.trim();
    const images = window.articleImages || [];
    
    if (!textContentValue && !requirementsValue) {
        alert('请至少填写文字资料或文章要求');
        return;
    }
    
    showLoading();
    try {
        const response = await fetch('/api/download-article-zip', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                text_content: textContentValue,
                requirements: requirementsValue,
                images: images,
                config: {
                    word_count: wordCount ? wordCount.value : '',
                    article_style: articleStyle ? articleStyle.value : '',
                    topic_tag: topicTag ? topicTag.value : '',
                    image_source: imageSource ? imageSource.value : ''
                }
            })
        });
        if (!response.ok) throw new Error('生成zip包失败');
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `article_${Date.now()}.zip`;
        document.body.appendChild(a);
        a.click();
        setTimeout(() => {
            window.URL.revokeObjectURL(url);
            a.remove();
        }, 1000);
    } catch (e) {
        alert('下载zip包失败：' + e.message);
    } finally {
        hideLoading();
    }
}

// 保存文章偏好设置
function saveArticlePreferences(preferences) {
    localStorage.setItem('articlePreferences', JSON.stringify(preferences));
}

// 加载文章偏好设置
function loadArticlePreferences() {
    const saved = localStorage.getItem('articlePreferences');
    if (saved) {
        try {
            const preferences = JSON.parse(saved);
            
            // 设置下拉选择框的值
            const wordCount = document.getElementById('wordCount');
            const articleStyle = document.getElementById('articleStyle');
            const topicTag = document.getElementById('topicTag');
            const imageSource = document.getElementById('imageSource');
            
            if (preferences.wordCount && wordCount) {
                wordCount.value = preferences.wordCount;
            }
            if (preferences.articleStyle && articleStyle) {
                articleStyle.value = preferences.articleStyle;
            }
            if (preferences.topicTag && topicTag) {
                topicTag.value = preferences.topicTag;
            }
            if (preferences.imageSource && imageSource) {
                imageSource.value = preferences.imageSource;
            }
        } catch (error) {
            console.error('加载文章偏好设置失败:', error);
        }
    }
}

// 文章管理功能
function setupArticleManageTab() {
    const articleList = document.getElementById('articleList');
    const addArticleBtn = document.getElementById('addArticleBtn');
    const articleModal = document.getElementById('articleModal');
    const closeArticleModal = document.getElementById('closeArticleModal');
    const articleModalTitle = document.getElementById('articleModalTitle');
    const articleTitleInput = document.getElementById('articleTitleInput');
    const articleContentInput = document.getElementById('articleContentInput');
    const saveArticleBtn = document.getElementById('saveArticleBtn');
    const articleSearchInput = document.getElementById('articleSearchInput');
    const articleSearchBtn = document.getElementById('articleSearchBtn');
    const articlePagination = document.getElementById('articlePagination');
    
    let editingId = null;
    let currentPage = 1;
    let currentQuery = '';
    let totalPages = 1;
    let perPage = 10;

    // 如果主要元素不存在则不初始化
    if (!articleList || !addArticleBtn || !articleModal || !closeArticleModal || !articleModalTitle || !articleTitleInput || !articleContentInput || !saveArticleBtn || !articleSearchInput || !articleSearchBtn || !articlePagination) {
        console.log('文章管理tab元素不完整，跳过初始化');
        return;
    }

    // 加载文章列表（带分页和搜索）
    async function loadArticles(page = 1, q = '') {
        articleList.innerHTML = '<p>加载中...</p>';
        articlePagination.innerHTML = '';
        try {
            const url = `/api/articles?page=${page}&per_page=${perPage}&q=${encodeURIComponent(q)}`;
            const res = await fetch(url);
            const data = await res.json();
            if (data.success) {
                if (data.articles.length === 0) {
                    articleList.innerHTML = '<p>暂无文章</p>';
                } else {
                    articleList.innerHTML = data.articles.map(a => `
                        <div class="article-item" style="display:flex;align-items:center;justify-content:space-between;padding:18px 20px;margin-bottom:12px;background:#fff;border-radius:10px;box-shadow:0 2px 8px rgba(0,0,0,0.04);">
                            <div class="article-info" style="flex:1;">
                                <div class="article-title" style="font-size:18px;font-weight:600;color:#2c3e50;">${a.title}</div>
                                <div class="article-meta" style="font-size:13px;color:#888;margin-top:4px;">
                                    ${a.created_at ? a.created_at.split('T')[0] : ''}
                                    ${a.topic_label ? `<span class='article-tag' style='display:inline-block;background:#f0f4fa;color:#3b5998;font-size:12px;padding:2px 10px;border-radius:12px;margin-left:10px;'>${a.topic_label}</span>` : ''}
                                </div>
                            </div>
                            <div class="article-actions" style="display:flex;gap:10px;">
                                <button class="btn-secondary" onclick="editArticle(${a.id}, '${encodeURIComponent(a.title)}', '${encodeURIComponent(a.content)}')"><i class="fas fa-edit"></i> 编辑</button>
                                <button class="btn-secondary" onclick="deleteArticle(${a.id})"><i class="fas fa-trash"></i> 删除</button>
                            </div>
                        </div>
                    `).join('');
                }
                // 分页条
                totalPages = data.total_pages;
                renderPagination(data.page, totalPages);
            } else {
                articleList.innerHTML = `<p style='color:red;'>加载失败：${data.error || '未知错误'}</p>`;
            }
        } catch (e) {
            articleList.innerHTML = `<p style='color:red;'>网络错误：${e.message}</p>`;
        }
    }

    // 渲染分页条
    function renderPagination(page, total) {
        if (total <= 1) { 
            articlePagination.innerHTML = ''; 
            return; 
        }
        let html = '';
        let start = Math.max(1, page - 2);
        let end = Math.min(total, page + 2);
        if (start > 1) html += `<button class="pagination-btn" data-page="1">首页</button>`;
        for (let i = start; i <= end; i++) {
            html += `<button class="pagination-btn${i === page ? ' active' : ''}" data-page="${i}">${i}</button>`;
        }
        if (end < total) html += `<button class="pagination-btn" data-page="${total}">末页</button>`;
        articlePagination.innerHTML = html;
        // 事件
        articlePagination.querySelectorAll('.pagination-btn').forEach(btn => {
            btn.onclick = function() {
                const p = parseInt(this.getAttribute('data-page'));
                if (p !== page) {
                    currentPage = p;
                    loadArticles(currentPage, currentQuery);
                }
            };
        });
    }

    // 搜索
    articleSearchBtn.onclick = function() {
        currentQuery = articleSearchInput.value.trim();
        currentPage = 1;
        loadArticles(currentPage, currentQuery);
    };
    articleSearchInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            articleSearchBtn.click();
        }
    });

    // 新建文章
    addArticleBtn.onclick = function() {
        editingId = null;
        articleModalTitle.textContent = '新建文章';
        articleTitleInput.value = '';
        articleContentInput.value = '';
        articleModal.style.display = 'flex';
    };
    
    // 关闭模态框
    closeArticleModal.onclick = function() {
        articleModal.style.display = 'none';
    };
    
    // 保存文章
    saveArticleBtn.onclick = async function() {
        const title = articleTitleInput.value.trim();
        const content = articleContentInput.value.trim();
        if (!title || !content) {
            alert('标题和内容不能为空');
            return;
        }
        if (editingId) {
            // 编辑
            const res = await fetch(`/api/articles/${editingId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ title, content })
            });
            const data = await res.json();
            if (data.success) {
                articleModal.style.display = 'none';
                loadArticles(currentPage, currentQuery);
            } else {
                alert('保存失败：' + (data.error || '未知错误'));
            }
        } else {
            // 新建
            const res = await fetch('/api/articles', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ title, content })
            });
            const data = await res.json();
            if (data.success) {
                articleModal.style.display = 'none';
                loadArticles(1, currentQuery);
            } else {
                alert('保存失败：' + (data.error || '未知错误'));
            }
        }
    };
    
    // 编辑文章（全局函数，供HTML调用）
    window.editArticle = function(id, title, content) {
        editingId = id;
        articleModalTitle.textContent = '编辑文章';
        articleTitleInput.value = decodeURIComponent(title);
        articleContentInput.value = decodeURIComponent(content);
        articleModal.style.display = 'flex';
    };
    
    // 删除文章（全局函数，供HTML调用）
    window.deleteArticle = async function(id) {
        if (!confirm('确定要删除这篇文章吗？')) return;
        const res = await fetch(`/api/articles/${id}`, { method: 'DELETE' });
        const data = await res.json();
        if (data.success) {
            loadArticles(currentPage, currentQuery);
        } else {
            alert('删除失败：' + (data.error || '未知错误'));
        }
    };
    
    // 批量删除全部文章
    const bulkDeleteBtn = document.getElementById('bulkDeleteBtn');
    const bulkDeleteConfirmModal = document.getElementById('bulkDeleteConfirmModal');
    const confirmBulkDeleteBtn = document.getElementById('confirmBulkDeleteBtn');
    const cancelBulkDeleteBtn = document.getElementById('cancelBulkDeleteBtn');

    if (bulkDeleteBtn && bulkDeleteConfirmModal) {
        bulkDeleteBtn.onclick = function() {
            bulkDeleteConfirmModal.style.display = 'flex';
        };
        if (cancelBulkDeleteBtn) {
            cancelBulkDeleteBtn.onclick = function() {
                bulkDeleteConfirmModal.style.display = 'none';
            };
        }
        if (confirmBulkDeleteBtn) {
            confirmBulkDeleteBtn.onclick = async function() {
                bulkDeleteConfirmModal.style.display = 'none';
                showLoading();
                const res = await fetch('/api/articles/bulk_delete', { method: 'DELETE' });
                hideLoading();
                const data = await res.json();
                if (data.success) {
                    alert('已删除全部文章，共删除 ' + (data.deleted || 0) + ' 篇');
                    loadArticles(1, '');
                } else {
                    alert('批量删除失败：' + (data.error || '未知错误'));
                }
            };
        }
    }

    // 文章管理tab相关
    const csvUploadBtn = document.getElementById('csvUploadBtn');
    const csvUploadInput = document.getElementById('csvUploadInput');

    if (csvUploadBtn && csvUploadInput) {
        csvUploadBtn.addEventListener('click', () => csvUploadInput.click());
        csvUploadInput.addEventListener('change', function() {
            if (this.files && this.files[0]) {
                handleCsvUpload(this.files[0]);
                this.value = '';
            }
        });
    }

    function handleCsvUpload(file) {
        if (!file.name.endsWith('.csv')) {
            alert('请上传CSV格式文件');
            return;
        }
        const formData = new FormData();
        formData.append('file', file);
        showLoading();
        fetch('/api/classify-csv', {
            method: 'POST',
            body: formData
        })
        .then(res => res.json())
        .then(data => {
            hideLoading();
            if (data.success) {
                alert('批量导入成功！共导入 ' + (data.count || 0) + ' 篇文章');
                // 刷新文章列表
                loadArticles();
            } else {
                alert('导入失败：' + (data.error || '未知错误'));
            }
        })
        .catch(err => {
            hideLoading();
            alert('导入失败：' + err);
        });
    }

    // 将loadArticles函数暴露到全局，供其他地方调用
    window.loadArticles = loadArticles;

    // 初始加载文章列表
    console.log('文章管理tab初始化完成，开始加载文章列表');
    loadArticles();
}

// 工具函数：格式化时间
function formatTime(date) {
    return date.toLocaleTimeString('zh-CN', {
        hour: '2-digit',
        minute: '2-digit'
    });
}

// 工具函数：生成随机ID
function generateId() {
    return Math.random().toString(36).substr(2, 9);
}

// 导出功能（如果需要在其他文件中使用）
window.AIAssistant = {
    addMessage,
    showLoading,
    hideLoading,
    switchTab,
    newChat,
    previewImage,
    downloadImage,
    addToArticle,
    removeArticleImage
}


// 智能推荐Tab联动主tab切换
function setupRecommendTab() {
  const userForm = document.getElementById('user-profile-form');
  const step1 = document.getElementById('recommend-step1');
  const recommendArticlesSection = document.getElementById('recommend-articles-section');
  const moreDiv = document.getElementById('more-articles');
  const backToProfileBtn = document.getElementById('backToProfileBtn');
  let userProfile = {};

  // 新增：推荐文章全文界面
  let articleDetailSection = document.getElementById('recommend-article-detail-section');
  if (!articleDetailSection) {
    articleDetailSection = document.createElement('div');
    articleDetailSection.id = 'recommend-article-detail-section';
    articleDetailSection.style.display = 'none';
    articleDetailSection.className = 'tab-content';
    recommendArticlesSection.parentNode.insertBefore(articleDetailSection, recommendArticlesSection.nextSibling);
  }

  // 渲染推荐文章列表（只显示标题）
  async function renderRecommendArticles(profile) {
    moreDiv.innerHTML = '<div style="padding:24px;text-align:center;color:#888;">正在为您推荐文章...</div>';
    try {
      // 1. 获取3篇兴趣相似文章（embedding+Milvus）
      const res = await fetch('/api/recommend-similar-articles?interest=' + encodeURIComponent(JSON.stringify(profile)) + '&limit=3');
      const data = await res.json();
      let similarHtml = '';
      let similarIds = [];
      if (data.success && data.articles && data.articles.length > 0) {
        const articles = data.articles.slice(0, 3);
        similarIds = articles.map(a => a.id);
        similarHtml = `
          <div style="margin-bottom:18px;font-size:20px;font-weight:700;color:#2d7af7;letter-spacing:1px;">
            <i class='fas fa-star' style='color:#f7b500;margin-right:6px;'></i>为您精选推荐
          </div>
          <div class="recommend-cards">
            ${articles.map(a => `
              <div class='article-recommend-item recommend-card' style='background:#f8fbff;border-radius:14px;padding:20px 24px;margin-bottom:18px;box-shadow:0 2px 8px rgba(45,122,247,0.07);transition:box-shadow .2s;cursor:pointer;border:1.5px solid #e3eefd;'
                data-article-id="${a.id}" data-title="${encodeURIComponent(a.title)}" data-content="${encodeURIComponent(a.content)}">
                <div class='recommend-title' style='font-weight:600;font-size:19px;color:#1a2b4c;line-height:1.4;'>${a.title}</div>
              </div>
            `).join('')}
          </div>
        `;
      } else {
        similarHtml = '<div style="color:#c00;">未找到与您兴趣相似的推荐文章</div>';
      }

      // 2. 获取2篇随机文章，排除前3篇
      let randomHtml = '';
      try {
        let excludeParam = '';
        if (similarIds.length > 0) {
          excludeParam = '&exclude_ids=' + encodeURIComponent(similarIds.join(','));
        }
        const res2 = await fetch('/api/recommend-random-articles?limit=2' + excludeParam);
        const data2 = await res2.json();
        if (data2.success && data2.articles && data2.articles.length > 0) {
          const randomArticles = data2.articles.slice(0, 2);
          randomHtml = `
            <div style="margin:32px 0 12px 0;font-size:18px;font-weight:600;color:#ff7a45;letter-spacing:1px;">
              <i class='fas fa-thumbs-up' style='color:#ff7a45;margin-right:6px;'></i>猜你喜欢
            </div>
            <div class="recommend-cards">
              ${randomArticles.map(a => `
                <div class='article-random-item recommend-card' style='background:#fff7f3;border-radius:14px;padding:20px 24px;margin-bottom:18px;box-shadow:0 2px 8px rgba(255,122,69,0.07);transition:box-shadow .2s;cursor:pointer;border:1.5px solid #ffe3d6;'
                  data-article-id="${a.id}" data-title="${encodeURIComponent(a.title)}" data-content="${encodeURIComponent(a.content)}">
                  <div class='recommend-title' style='font-weight:600;font-size:19px;color:#a14a00;line-height:1.4;'>${a.title}</div>
                </div>
              `).join('')}
            </div>
          `;
        }
      } catch (e) {
        randomHtml = '';
      }

      moreDiv.innerHTML = similarHtml + randomHtml;
      // 绑定点击事件，显示全文界面
      moreDiv.querySelectorAll('.recommend-card').forEach(card => {
        card.addEventListener('click', function() {
          const title = decodeURIComponent(this.dataset.title);
          const content = decodeURIComponent(this.dataset.content);
          showArticleDetail(title, content);
        });
      });
    } catch (e) {
      moreDiv.innerHTML = '<div style="color:#c00;">获取推荐文章失败，请稍后重试。</div>';
    }
  }

  // 显示文章全文界面，并允许修改兴趣
  function showArticleDetail(title, content) {
    recommendArticlesSection.style.display = 'none';
    articleDetailSection.style.display = 'block';
    articleDetailSection.innerHTML = `
      <div style="padding:32px 24px;max-width:700px;margin:0 auto;">
        <div style="font-size:26px;font-weight:800;color:#2d7af7;margin-bottom:18px;">${title}</div>
        <div style="font-size:17px;color:#333;line-height:1.8;margin-bottom:32px;">${content}</div>
        <div style="text-align:center;margin-top:32px;">
          <button type="button" id="cancelDetailBtn" style="background:#eee;color:#333;padding:8px 22px;border:none;border-radius:6px;font-size:15px;cursor:pointer;">返回推荐列表</button>
        </div>
      </div>
    `;
    const cancelBtn = document.getElementById('cancelDetailBtn');
    if (cancelBtn) {
      cancelBtn.addEventListener('click', function() {
        articleDetailSection.style.display = 'none';
        recommendArticlesSection.style.display = 'block';
      });
    }
  }

  if (userForm && step1 && recommendArticlesSection) {
    userForm.addEventListener('submit', function(e) {
      e.preventDefault();
      const formData = new FormData(userForm);
      userProfile = {};
      formData.forEach((v, k) => userProfile[k] = v);
      // 隐藏兴趣填写，显示推荐文章区域
      step1.style.display = 'none';
      recommendArticlesSection.style.display = 'block';
      renderRecommendArticles(userProfile);
    });
  }

  if (backToProfileBtn && step1 && recommendArticlesSection) {
    backToProfileBtn.addEventListener('click', function() {
      recommendArticlesSection.style.display = 'none';
      step1.style.display = 'block';
      if (userForm) userForm.reset();
      if (moreDiv) moreDiv.innerHTML = '';
      // 重置兴趣
      userProfile = {};
    });
  }
}

