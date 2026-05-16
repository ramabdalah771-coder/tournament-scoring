
/**
 * تهيئة التطبيق عند تحميل الصفحة
 */
document.addEventListener('DOMContentLoaded', function() {
    // تهيئة القوائم المنسدلة للجوال
    initMobileMenu();

    // تهيئة تأثيرات التمرير
    initScrollEffects();

  // تهيئة نظام الإشعارات
    initNotifications();

    // تهيئة المؤقتات
    initTimers();

    // تهيئة النماذج التفاعلية
    initInteractiveForms();

    // تهيئة التحقق من النماذج
    initFormValidation();
});

/**
 * تهيئة القائمة للجوال
 */
function initMobileMenu() {
    const mobileMenuBtn = document.querySelector('.mobile-menu-btn');
    const navMenu = document.querySelector('.nav-menu');

    if (mobileMenuBtn && navMenu) {
        mobileMenuBtn.addEventListener('click', function() {
            navMenu.classList.toggle('active');

            // تأثير أيقونة القائمة
            const icon = mobileMenuBtn.querySelector('i');
            if (navMenu.classList.contains('active')) {
                icon.classList.remove('fa-bars');
                icon.classList.add('fa-times');
            } else {
                icon.classList.remove('fa-times');
                icon.classList.add('fa-bars');
            }
        });

        // إغلاق القائمة عند النقر خارجها
        document.addEventListener('click', function(e) {
            if (!mobileMenuBtn.contains(e.target) && !navMenu.contains(e.target)) {
                navMenu.classList.remove('active');
                const icon = mobileMenuBtn.querySelector('i');
                icon.classList.remove('fa-times');
                icon.classList.add('fa-bars');
            }
        });
    }
}

/**
 * تهيئة تأثيرات التمرير
 */
function initScrollEffects() {
    // تأثير الظهور عند التمرير
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    const observer = new IntersectionObserver(function(entries) {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
            }
        });
    }, observerOptions);

    // مراقبة العناصر القابلة للظهور
    document.querySelectorAll('.event-card, .rule-card, .podium-item').forEach(el => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(30px)';
        el.style.transition = 'all 0.6s ease';
        observer.observe(el);
    });

    // إضافة كلاس الظهور
    document.addEventListener('scroll', function() {
        document.querySelectorAll('.event-card, .rule-card, .podium-item').forEach(el => {
            if (el.getBoundingClientRect().top < window.innerHeight - 100) {
                el.style.opacity = '1';
                el.style.transform = 'translateY(0)';
            }
        });
    });

    // تأثير شريط التنقل
    const navbar = document.querySelector('.navbar');
    if (navbar) {
        window.addEventListener('scroll', function() {
            if (window.scrollY > 50) {
                navbar.style.boxShadow = '0 4px 20px rgba(0,0,0,0.1)';
            } else {
                navbar.style.boxShadow = '';
            }
        });
    }
}

/**
 * تهيئة التحقق من النماذج
 */
function initFormValidation() {
    // التحقق من نموذج التسجيل
    const registerForm = document.getElementById('registrationForm');
    if (registerForm) {
        registerForm.addEventListener('submit', function(e) {
            const participantType = document.querySelector('input[name="participant_type"]:checked');

            if (!participantType) {
                e.preventDefault();
                showAlert('{% if language == "ar" %}الرجاء اختيار نوع المشاركة{% else %}Please select participation type{% endif %}', 'warning');
                return;
            }

            // التحقق من الحقول المطلوبة
            const requiredFields = registerForm.querySelectorAll('[required]');
            let isValid = true;

            requiredFields.forEach(field => {
                if (!field.value.trim()) {
                    isValid = false;
                    field.style.borderColor = '#e74c3c';
                } else {
                    field.style.borderColor = '';
                }
            });

            if (!isValid) {
                e.preventDefault();
                showAlert('{% if language == "ar" %}الرجاء ملء جميع الحقول المطلوبة{% else %}Please fill all required fields{% endif %}', 'warning');
            }
        });

        // إزالة لون الخطأ عند الكتابة
        registerForm.querySelectorAll('input').forEach(input => {
            input.addEventListener('input', function() {
                this.style.borderColor = '';
            });
        });
    }

    // التحقق من نموذج الحدث
    const challengeForm = document.getElementById('challengeForm');
    if (challengeForm) {
        challengeForm.addEventListener('submit', function(e) {
            // التحقق من الإجابات
            const requiredInputs = challengeForm.querySelectorAll('[required]');
            let isValid = true;

            requiredInputs.forEach(input => {
                if (!input.value.trim()) {
                    isValid = false;
                    input.style.borderColor = '#e74c3c';
                }
            });

            if (!isValid) {
                e.preventDefault();
                showAlert('{% if language == "ar" %}الرجاء الإجابة على جميع الأسئلة{% else %}Please answer all questions{% endif %}', 'warning');
            }
        });
    }
}

/**
 * تهيئة المؤقتات
 */
function initTimers() {
    // مؤقت الذاكرة الرقمية
    const startMemoryBtn = document.getElementById('startMemory');
    const memoryDisplay = document.getElementById('memoryDisplay');
    const memoryInput = document.getElementById('memoryInput');

    if (startMemoryBtn && memoryDisplay && memoryInput) {
        startMemoryBtn.addEventListener('click', function() {
            // إخفاء زر البدء
            startMemoryBtn.style.display = 'none';

            // عرض المؤقت
            const timerSection = document.getElementById('timerSection');
            const timerDisplay = document.getElementById('timerDisplay');

            if (timerSection) {
                timerSection.style.display = 'block';
            }

            // العد التنازلي 3 ثوانٍ
            let timeLeft = 3;
            timerDisplay.textContent = timeLeft;

            const timer = setInterval(function() {
                timeLeft--;
                timerDisplay.textContent = timeLeft;

                if (timeLeft <= 0) {
                    clearInterval(timer);

                    // إخفاء الرقم وإظهار حقل الإدخال
                    if (memoryDisplay) {
                        memoryDisplay.style.display = 'none';
                    }
                    if (timerSection) {
                        timerSection.style.display = 'none';
                    }
                    if (memoryInput) {
                        memoryInput.style.display = 'block';
                        // تركيز حقل الإدخال
                        const input = memoryInput.querySelector('input');
                        if (input) {
                            input.focus();
                        }
                    }
                }
            }, 1000);
        });
    }
}

/**
 * تهيئة النماذج التفاعلية
 */
function initInteractiveForms() {
    // اختيار نوع المشاركة
    const typeOptions = document.querySelectorAll('.type-option');
    const individualFields = document.querySelector('.individual-fields');
    const teamFields = document.querySelector('.team-fields');

    typeOptions.forEach(option => {
        option.addEventListener('click', function() {
            const value = this.querySelector('input').value;

            // تحديث النشط
            typeOptions.forEach(opt => opt.classList.remove('active'));
            this.classList.add('active');

            // إظهار/إخفاء الحقول
            if (value === 'individual') {
                if (individualFields) individualFields.style.display = 'block';
                if (teamFields) teamFields.style.display = 'none';
            } else {
                if (individualFields) individualFields.style.display = 'none';
                if (teamFields) teamFields.style.display = 'block';
            }
        });
    });

    // بطاقات الوجبات
    const mealCards = document.querySelectorAll('.meal-card');
    mealCards.forEach(card => {
        card.addEventListener('click', function() {
            const input = this.querySelector('input[type="radio"]');
            if (input) {
                input.checked = true;

                // تحديث المظهر
                mealCards.forEach(c => c.classList.remove('selected'));
                this.classList.add('selected');

                // تحديث المجموع
                updateCaloriesTotal();
            }
        });
    });
}

/**
 * تحديث مجموع السعرات
 */
function updateCaloriesTotal() {
    let total = 0;
    for (let i = 1; i <= 5; i++) {
        const selected = document.querySelector(`input[name="meal_${i}"]:checked`);
        if (selected) {
            total += parseInt(selected.value);
        }
    }

    const totalElement = document.getElementById('totalCalories');
    if (totalElement) {
        totalElement.textContent = total;

        // تغيير اللون حسب المجموع
        if (total > 2000) {
            totalElement.style.color = '#e74c3c';
        } else {
            totalElement.style.color = '#27ae60';
        }
    }
}

/**
 * تهيئة نظام الإشعارات
 */
function initNotifications() {
    // إشعارات SweetAlert
    window.showAlert = function(message, type = 'info') {
        const icons = {
            info: 'info',
            success: 'success',
            warning: 'warning',
            error: 'error'
        };

        Swal.fire({
            icon: icons[type] || 'info',
            title: message,
            showConfirmButton: true,
            confirmButtonText: '{% if language == "ar" %}حسناً{% else %}OK{% endif %}',
            timer: type === 'success' ? 3000 : null,
            timerProgressBar: type === 'success'
        });
    };

    // إظهار رسالة الترحيب
    const welcomeMessage = document.getElementById('welcomeMessage');
    if (welcomeMessage) {
        setTimeout(() => {
            welcomeMessage.style.display = 'block';
        }, 1000);
    }
}

/**
 * دالة لتحديث
 */
function updateProgressBar(elementId, percentage) {
    const element = document.getElementById(elementId);
    if (element) {
        element.style.width = percentage + '%';
    }
}

/**
 * دالة لتنسيق الأرقام
 */
function formatNumber(num) {
    return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

/**
 * دالة لتبديل السمة
 */
function toggleTheme() {
    const body = document.body;
    body.classList.toggle('dark-mode');

    // حفظ التفضيل
    const isDark = body.classList.contains('dark-mode');
    localStorage.setItem('theme', isDark ? 'dark' : 'light');
}

/**
 * دالة للتحقق من صحة الرقم الجامعي
 */
function validateStudentId(id) {
    // التحقق من أن الرقم مكون من أرقام فقط
    const regex = /^\d+$/;
    return regex.test(id);
}

/**
 * دالة لعرض الوقت المتبقي
 */
function startCountdown(seconds, displayId) {
    let timeLeft = seconds;
    const display = document.getElementById(displayId);

    if (!display) return;

    const timer = setInterval(function() {
        timeLeft--;

        if (timeLeft <= 0) {
            clearInterval(timer);
            display.textContent = '0';
        } else {
            display.textContent = timeLeft;
        }
    }, 1000);

    return timer;
}

/**
 * دالة لتحميل البيانات ديناميكياً
 */
async function loadData(url) {
    try {
        const response = await fetch(url);
        if (!response.ok) {
            throw new Error('Network response was not ok');
        }
        return await response.json();
    } catch (error) {
        console.error('Error loading data:', error);
        return null;
    }
}

/**
 * دالة لإرسال البيانات
 */
async function postData(url, data) {
    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });

        if (!response.ok) {
            throw new Error('Network response was not ok');
        }

        return await response.json();
    } catch (error) {
        console.error('Error posting data:', error);
        return null;
    }
}

/**
 * دالة لتحديث القائمة
 */
function updateLeaderboard() {
    // يمكن إضافة تحديث تلقائي للمتصدرين
    console.log('Leaderboard update triggered');
}

/**
 * دالة للتعامل مع الأخطاء
 */
function handleError(error) {
    console.error('Error:', error);
    showAlert('{% if language == "ar" %}حدث خطأ، يرجى المحاولة مرة أخرى{% else %}An error occurred, please try again{% endif %}', 'error');
}

// تصدير الدوال للاستخدام العام
window.TournamentSystem = {
    showAlert,
    formatNumber,
    toggleTheme,
    validateStudentId,
    loadData,
    postData,
    updateLeaderboard,
    handleError
};
