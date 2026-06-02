// PDF生成
document.getElementById('download-pdf-btn')?.addEventListener('click', async function() {
    const btn = this;
    btn.disabled = true;
    btn.textContent = 'PDF生成中...';
    
    try {
        const element = document.querySelector('.pamphlet-container');
        const canvas = await html2canvas(element, {
            scale: 2,
            useCORS: true,
            logging: false
        });
        
        const imgData = canvas.toDataURL('image/png');
        const pdf = new jspdf.jsPDF('p', 'mm', 'a4');
        const imgWidth = 210;
        const imgHeight = canvas.height * imgWidth / canvas.width;
        
        pdf.addImage(imgData, 'PNG', 0, 0, imgWidth, imgHeight);
        pdf.save('fukuoka-plan.pdf');
        
        btn.disabled = false;
        btn.textContent = 'PDFダウンロード';
    } catch (error) {
        console.error('PDF生成エラー:', error);
        alert('PDF生成に失敗しました');
        btn.disabled = false;
        btn.textContent = 'PDFダウンロード';
    }
});

// 食事なし警告チェック
window.addEventListener('DOMContentLoaded', function() {
    // 食事なし警告
    if (sessionStorage.getItem('noMealWarning') === 'true') {
        const mealWarning = document.getElementById('meal-warning');
        if (mealWarning) {
            mealWarning.style.display = 'block';
        }
        sessionStorage.removeItem('noMealWarning');
    }
    
    // 夜景なし警告（朝から半日）
    if (sessionStorage.getItem('noNightViewWarning') === 'true') {
        const nightViewWarning = document.getElementById('night-view-warning');
        if (nightViewWarning) {
            nightViewWarning.style.display = 'block';
        }
        sessionStorage.removeItem('noNightViewWarning');
    }
});
