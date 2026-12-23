/**
 * Hasanboy_dev — Portfolio JavaScript
 * Responsive Menu, Glassmorphic Modal & Interactive Features
 * Google Account Authentication & Dynamic Projects Management System
 */

document.addEventListener('DOMContentLoaded', () => {
  // ====================================================
  // CONSTANTS & KEYS
  // ====================================================
  const OWNER_TG_USERNAME = 'khomidjonovh';
  const OWNER_TG_ID = '7034211289';
  const OWNER_PHONE_CLEAN = '774597750';
  const ADMIN_EMAIL = 'hasanboy.azizjonovich@gmail.com';
  const AUTH_STORAGE_KEY = 'hasanboy_portfolio_admin_auth';
  const CUSTOM_PROJECTS_KEY = 'hasanboy_portfolio_custom_projects';
  const TRASH_STORAGE_KEY = 'hasanboy_portfolio_deleted_archive';
  const GH_USERNAME = 'Hasanboy-Homidjonov';
  const GH_CACHE_KEY = 'hasanboy_gh_repo_count_cache';
  const GH_ETAG_KEY = 'hasanboy_gh_repo_etag_cache';
  const BASE_GH_REPOS = 66;
  const BASE_LIVE_PROJECTS = 20;
  const BASE_NETLIFY_PROJECTS = 36;
  const BASE_DOM_PROJECTS = 12;
  let liveGhRepoCount = BASE_GH_REPOS;
  let liveProjectsCount = BASE_LIVE_PROJECTS;
  let liveNetlifyCount = BASE_NETLIFY_PROJECTS;

  // ====================================================
  // 1. TOAST BILDIRISHNOMA TIZIMI
  // ====================================================
  const customToast = document.getElementById('customToast');
  const toastIcon = document.getElementById('toastIcon');
  const toastTitle = document.getElementById('toastTitle');
  const toastMessage = document.getElementById('toastMessage');
  let toastTimer = null;

  function showToast(title, message, type = 'success') {
    if (!customToast) return;
    if (toastTimer) clearTimeout(toastTimer);

    toastTitle.textContent = title;
    toastMessage.textContent = message;

    if (type === 'error') {
      toastIcon.className = 'toast-icon toast-error';
      toastIcon.textContent = '✕';
    } else {
      toastIcon.className = 'toast-icon';
      toastIcon.textContent = '✓';
    }

    customToast.classList.add('is-shown');
    toastTimer = setTimeout(() => {
      customToast.classList.remove('is-shown');
    }, 3800);
  }

  // ====================================================
  // 2. MOBIL MENYU (HAMBURGER & DRAWER)
  // ====================================================
  const mobileMenuBtn = document.getElementById('mobileMenuBtn');
  const mobileNavDrawer = document.getElementById('mobileNavDrawer');
  const mobileNavOverlay = document.getElementById('mobileNavOverlay');
  const mobileDrawerClose = document.getElementById('mobileDrawerClose');
  const mobileLinks = document.querySelectorAll('.mobile-nav-link, .btn-drawer, .btn-cv-drawer');

  function openMobileMenu() {
    if (!mobileNavDrawer) return;
    mobileNavDrawer.classList.add('is-open');
    if (mobileNavOverlay) mobileNavOverlay.classList.add('is-open');
    if (mobileMenuBtn) {
      mobileMenuBtn.classList.add('is-active');
      mobileMenuBtn.setAttribute('aria-expanded', 'true');
    }
    mobileNavDrawer.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
  }

  function closeMobileMenu() {
    if (!mobileNavDrawer) return;
    mobileNavDrawer.classList.remove('is-open');
    if (mobileNavOverlay) mobileNavOverlay.classList.remove('is-open');
    if (mobileMenuBtn) {
      mobileMenuBtn.classList.remove('is-active');
      mobileMenuBtn.setAttribute('aria-expanded', 'false');
    }
    mobileNavDrawer.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
  }

  if (mobileMenuBtn) {
    mobileMenuBtn.addEventListener('click', () => {
      const isOpen = mobileNavDrawer && mobileNavDrawer.classList.contains('is-open');
      if (isOpen) {
        closeMobileMenu();
      } else {
        openMobileMenu();
      }
    });
  }

  if (mobileDrawerClose) mobileDrawerClose.addEventListener('click', closeMobileMenu);
  if (mobileNavOverlay) mobileNavOverlay.addEventListener('click', closeMobileMenu);

  mobileLinks.forEach(link => {
    link.addEventListener('click', closeMobileMenu);
  });

  // ====================================================
  // 3. ASOSIY GLASSMORPHISM MODAL OYNASI
  // ====================================================
  const modalOverlay = document.getElementById('glassModalOverlay');
  const modalCloseBtn = document.getElementById('glassModalCloseBtn');
  const modalCloseSecondary = document.getElementById('modalCloseSecondaryBtn');
  const modalTitle = document.getElementById('modalTitle');
  const modalSubtitle = document.getElementById('modalSubtitle');
  const modalBody = document.getElementById('modalBody');
  const modalPrimaryBtn = document.getElementById('modalPrimaryBtn');

  function openModal(data) {
    if (!modalOverlay) return;
    if (modalTitle) modalTitle.textContent = data.title || 'Hasanboy Homidjonov';
    if (modalSubtitle) modalSubtitle.textContent = data.subtitle || 'Full-Stack & Python Developer';
    if (modalBody) modalBody.innerHTML = data.contentHtml || '';

    if (modalPrimaryBtn) {
      if (data.primaryBtn) {
        modalPrimaryBtn.style.display = 'inline-flex';
        modalPrimaryBtn.href = data.primaryBtn.url;
        modalPrimaryBtn.innerHTML = `<span>${data.primaryBtn.text}</span> ↗`;
      } else {
        modalPrimaryBtn.style.display = 'none';
      }
    }

    modalOverlay.classList.add('is-open');
    modalOverlay.setAttribute('aria-hidden', 'false');
    document.body.classList.add('modal-open');
  }

  function closeModal() {
    if (!modalOverlay) return;
    modalOverlay.classList.remove('is-open');
    modalOverlay.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('modal-open');
  }

  if (modalCloseBtn) modalCloseBtn.addEventListener('click', closeModal);
  if (modalCloseSecondary) modalCloseSecondary.addEventListener('click', closeModal);

  if (modalOverlay) {
    modalOverlay.addEventListener('click', (e) => {
      if (e.target === modalOverlay) closeModal();
    });
  }

  // ====================================================
  // 4. TELEGRAM AUTH & ADMIN BOSHQARUV TIZIMI
  // ====================================================
  const authModal = document.getElementById('adminAuthModal');
  const authModalCloseBtn = document.getElementById('authModalCloseBtn');
  const adminToolbar = document.getElementById('adminToolbar');
  const headerConnectBtn = document.getElementById('headerConnectBtn');
  const headerConnectIcon = document.getElementById('headerConnectIcon');
  const headerConnectTitle = document.getElementById('headerConnectTitle');
  const headerConnectTag = document.getElementById('headerConnectTag');
  const drawerConnectBtn = document.getElementById('drawerConnectBtn');
  const drawerConnectIcon = document.getElementById('drawerConnectIcon');
  const drawerConnectTitle = document.getElementById('drawerConnectTitle');
  const drawerConnectTag = document.getElementById('drawerConnectTag');
  const tgModalDynamicBody = document.getElementById('tgModalDynamicBody');

  // Asl telefon SVG ikonkasi (qimirlab turuvchi)
  const defaultPhoneSvgIcon = `
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" class="phone-ring-svg">
      <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>
    </svg>
  `;

  // Faqat Hasanboy (@KhomidjonovH, ID: 7034211289) profili orqali kirilganda admin ruxsatini berish
  function getAdminAuth() {
    try {
      const data = localStorage.getItem(AUTH_STORAGE_KEY);
      if (!data) return null;
      const parsed = JSON.parse(data);
      if (parsed && parsed.role === 'admin') {
        const u = (parsed.username || '').replace('@', '').trim().toLowerCase();
        const id = (parsed.userId || '').toString().trim();
        const p = (parsed.phone || '').replace(/[\s+-]/g, '');
        const email = (parsed.email || '').trim().toLowerCase();

        if (
          parsed.isOwner === true ||
          u === OWNER_TG_USERNAME ||
          id === OWNER_TG_ID ||
          p.includes(OWNER_PHONE_CLEAN) ||
          email === ADMIN_EMAIL.toLowerCase()
        ) {
          return parsed;
        }
      }
      return null;
    } catch (e) {
      return null;
    }
  }

  // Boshqa akkaunt bilan (Mehmon) kiritilganmi?
  function getGuestAuth() {
    try {
      const data = localStorage.getItem(AUTH_STORAGE_KEY);
      if (!data) return null;
      const parsed = JSON.parse(data);
      if (parsed && parsed.role === 'guest') {
        return parsed;
      }
      return null;
    } catch (e) {
      return null;
    }
  }

  function setAdminAuth(profile) {
    localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(profile));
    updateAuthUI();
  }

  function setGuestAuth(profile) {
    localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(profile));
    updateAuthUI();
  }

  function clearAdminAuth() {
    localStorage.removeItem(AUTH_STORAGE_KEY);
    updateAuthUI();
  }

  function removeDeleteButtonsFromCards() {
    const delButtons = document.querySelectorAll('.btn-delete-project');
    delButtons.forEach(btn => btn.remove());
  }

  // Sayt ko'rinishini foydalanuvchi holatiga moslash
  function updateAuthUI() {
    const admin = getAdminAuth();
    const guest = getGuestAuth();

    if (admin) {
      // 1. FOYDALANUVCHI HASANBOY (EGA / ADMIN)
      document.body.classList.add('admin-mode-active');
      if (adminToolbar) adminToolbar.style.display = 'block';
      ensureDeleteButtonsOnCards();

      // Header "Bog'lanish" tugmasini aktiv holatga keltirish
      if (headerConnectBtn) {
        headerConnectBtn.classList.add('is-connected');
        if (headerConnectIcon) headerConnectIcon.innerHTML = `<img src="images/icon.jpg" class="nav-cta-avatar-thumb" alt="Hasanboy">`;
        if (headerConnectTitle) headerConnectTitle.textContent = 'Hasanboy (Ega)';
        if (headerConnectTag) headerConnectTag.textContent = 'Admin • Faol';
      }

      // Drawer CTA
      if (drawerConnectBtn) {
        drawerConnectBtn.classList.add('is-connected');
        if (drawerConnectIcon) drawerConnectIcon.innerHTML = `<img src="images/icon.jpg" class="nav-cta-avatar-thumb" alt="Hasanboy">`;
        if (drawerConnectTitle) drawerConnectTitle.textContent = 'Hasanboy (Ega)';
        if (drawerConnectTag) drawerConnectTag.textContent = 'Admin • Faol';
      }
    } else if (guest) {
      // 2. FOYDALANUVCHI BOSHQA AKKAUNT (MEHMON)
      // Loyihalarni qo'shish va o'chirish KO'RSATILMAYDI! Sof chiroyli sayt ko'rinadi!
      document.body.classList.remove('admin-mode-active');
      if (adminToolbar) adminToolbar.style.display = 'none';
      removeDeleteButtonsFromCards();

      const displayGuestName = guest.username || 'Mehmon';

      if (headerConnectBtn) {
        headerConnectBtn.classList.add('is-connected');
        if (headerConnectIcon) headerConnectIcon.innerHTML = `<span style="font-size:16px;">👤</span>`;
        if (headerConnectTitle) headerConnectTitle.textContent = displayGuestName;
        if (headerConnectTag) headerConnectTag.textContent = 'Mehmon • Bog\'langan';
      }

      if (drawerConnectBtn) {
        drawerConnectBtn.classList.add('is-connected');
        if (drawerConnectIcon) drawerConnectIcon.innerHTML = `<span style="font-size:16px;">👤</span>`;
        if (drawerConnectTitle) drawerConnectTitle.textContent = displayGuestName;
        if (drawerConnectTag) drawerConnectTag.textContent = 'Mehmon • Bog\'langan';
      }
    } else {
      // 3. MEHMON BOG'LANISHNI BOSMAGAN (STANDART HOLAT)
      // Hech qanday boshqaruv yoki o'chirish tugmalari yo'q, sayt toza ko'rinadi
      document.body.classList.remove('admin-mode-active');
      if (adminToolbar) adminToolbar.style.display = 'none';
      removeDeleteButtonsFromCards();

      if (headerConnectBtn) {
        headerConnectBtn.classList.remove('is-connected');
        if (headerConnectIcon) headerConnectIcon.innerHTML = defaultPhoneSvgIcon;
        if (headerConnectTitle) headerConnectTitle.textContent = 'Bog\'lanish';
        if (headerConnectTag) headerConnectTag.textContent = '';
      }

      if (drawerConnectBtn) {
        drawerConnectBtn.classList.remove('is-connected');
        if (drawerConnectIcon) drawerConnectIcon.innerHTML = defaultPhoneSvgIcon;
        if (drawerConnectTitle) drawerConnectTitle.textContent = 'Bog\'lanish';
        if (drawerConnectTag) drawerConnectTag.textContent = '';
      }
    }
  }

  // Modal ichidagi kontentni dinamik tarzda yangilash
  function renderAuthModalBody() {
    if (!tgModalDynamicBody) return;
    const admin = getAdminAuth();

    if (admin) {
      // 1. HASANBOY (EGA / ADMIN) HISOBI AVTOMATIK ANIQLANGAN HOLAT
      tgModalDynamicBody.innerHTML = `
        <div class="tg-connected-view">
          <div class="tg-connected-badge">
            <span class="tg-sticker tg-anim-fire">👑</span>
            <span>Loyiha Egasi (Hasanboy Homidjonov) hisobi faol</span>
          </div>

          <div class="contact-methods-grid">
            <a href="https://t.me/hasanboy_dev_bot?start=contact" target="_blank" rel="noopener noreferrer" class="contact-method-card contact-method-tg">
              <div class="contact-method-left">
                <span class="contact-method-icon tg-sticker tg-anim-bot">🤖</span>
                <div class="contact-method-text">
                  <strong>Rasmiy Bot (Admin Panel &amp; Buyurtmalar)</strong>
                  <small>@hasanboy_dev_bot • 24/7 Faol</small>
                </div>
              </div>
              <span class="contact-method-arrow">↗</span>
            </a>
            <a href="tel:+998774597750" class="contact-method-card contact-method-phone">
              <div class="contact-method-left">
                <span class="contact-method-icon tg-sticker tg-anim-zap">📞</span>
                <div class="contact-method-text">
                  <strong>Telefon raqamim</strong>
                  <small>+998 77 459 77 50</small>
                </div>
              </div>
              <span class="contact-method-arrow">↗</span>
            </a>
            <a href="https://mail.google.com/mail/?view=cm&fs=1&to=hasanboy.azizjonovich@gmail.com" target="_blank" rel="noopener noreferrer" class="contact-method-card contact-method-email">
              <div class="contact-method-left">
                <span class="contact-method-icon tg-sticker tg-anim-chart">✉️</span>
                <div class="contact-method-text">
                  <strong>Email pochtam</strong>
                  <small>hasanboy.azizjonovich@gmail.com</small>
                </div>
              </div>
              <span class="contact-method-arrow">↗</span>
            </a>
          </div>

          <div class="tg-connected-actions" style="margin-top: 10px;">
            <button type="button" class="btn btn-primary" id="modalAddProjShortcutBtn" style="justify-content: center; padding: 12px;">
              <span class="tg-sticker tg-anim-rocket">🚀</span>
              <span>＋ Yangi Loyiha Qo'shish</span>
            </button>
            <button type="button" class="btn btn-ghost" id="modalTrashShortcutBtn" style="justify-content: center; padding: 12px;">
              <span class="tg-sticker tg-anim-tools">🗑️</span>
              <span>O'chirilganlar Arxivi</span>
            </button>
            <button type="button" class="btn btn-logout-admin" id="modalLogoutBtn" style="justify-content: center; padding: 11px; margin-top: 2px;">
              <span>Chiqish (Mehmon rejimiga o'tish)</span>
            </button>
          </div>
        </div>
      `;
    } else {
      // 2. MEHMONLAR UCHUN RASMIY BOT ORQALI ALOQA MODALI
      tgModalDynamicBody.innerHTML = `
        <div class="contact-methods-grid">
          <!-- 1. RASMIY BOT ORQALI TAKLIF / BUYURTMA -->
          <a href="https://t.me/hasanboy_dev_bot?start=order_web" target="_blank" rel="noopener noreferrer" class="contact-method-card contact-method-tg">
            <div class="contact-method-left">
              <span class="contact-method-icon tg-sticker tg-anim-bot">🤖</span>
              <div class="contact-method-text">
                <strong>Bot orqali taklif / buyurtma yuborish</strong>
                <small>@hasanboy_dev_bot • Darhol Hasanboyga yetkaziladi</small>
              </div>
            </div>
            <span class="contact-method-arrow">↗</span>
          </a>

          <!-- 2. BOT ORQALI RAQAM / TELEGRAM / EMAIL QOLDIRISH -->
          <a href="https://t.me/hasanboy_dev_bot?start=contact" target="_blank" rel="noopener noreferrer" class="contact-method-card contact-method-phone">
            <div class="contact-method-left">
              <span class="contact-method-icon tg-sticker tg-anim-zap">📞</span>
              <div class="contact-method-text">
                <strong>Bog'lanish (Raqam / Email qoldirish)</strong>
                <small>Bot orqali raqamingizni qoldiring — o'zimiz aloqaga chiqamiz</small>
              </div>
            </div>
            <span class="contact-method-arrow">↗</span>
          </a>

          <!-- 3. HAMKORLIK VA REKLAMA TAKLIFI -->
          <a href="https://t.me/hasanboy_dev_bot?start=collab" target="_blank" rel="noopener noreferrer" class="contact-method-card contact-method-email">
            <div class="contact-method-left">
              <span class="contact-method-icon tg-sticker tg-anim-chart">📢</span>
              <div class="contact-method-text">
                <strong>Hamkorlik &amp; Reklama taklifi</strong>
                <small>Hasanboy | Dev (@hasanboy_dev • 2,700+ obunachi)</small>
              </div>
            </div>
            <span class="contact-method-arrow">↗</span>
          </a>
        </div>
      `;
    }
  }

  function openAuthModal() {
    if (!authModal) return;
    renderAuthModalBody();
    authModal.classList.add('is-open');
    authModal.setAttribute('aria-hidden', 'false');
    document.body.classList.add('modal-open');
  }

  function closeAuthModal() {
    if (!authModal) return;
    authModal.classList.remove('is-open');
    authModal.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('modal-open');
  }

  if (authModalCloseBtn) authModalCloseBtn.addEventListener('click', closeAuthModal);

  if (authModal) {
    authModal.addEventListener('click', (e) => {
      if (e.target === authModal) closeAuthModal();
    });
  }

  // "Bog'lanish" tugmalari bosilganda to'g'ridan-to'g'ri Telegram Auth modalini ochish
  if (headerConnectBtn) {
    headerConnectBtn.addEventListener('click', (e) => {
      e.preventDefault();
      openAuthModal();
    });
  }

  if (drawerConnectBtn) {
    drawerConnectBtn.addEventListener('click', (e) => {
      e.preventDefault();
      closeMobileMenu();
      openAuthModal();
    });
  }

  function showAuthAlert(message, type = 'error') {
    const alertBox = document.getElementById('authAlertBox');
    if (!alertBox) return;
    alertBox.className = `tg-alert-box alert-${type}`;
    alertBox.innerHTML = message;
    alertBox.style.display = 'block';
  }

  // Telegram hisobni solishtirish va autentifikatsiya qilish
  function handleAccountVerification() {
    const inputEl = document.getElementById('tgAccountInput');
    const val = inputEl ? inputEl.value.trim() : '';
    if (!val) {
      showToast('Xatolik', 'Iltimos, Telegram username yoki ID kiriting.', 'error');
      return;
    }

    const clean = val.replace('@', '').toLowerCase();
    if (clean === OWNER_TG_USERNAME || clean === OWNER_TG_ID || clean.includes(OWNER_PHONE_CLEAN)) {
      // 1. Hisob egasi (Hasanboy) tanildi
      setAdminAuth({
        role: 'admin',
        isOwner: true,
        name: 'Hasanboy Homidjonov',
        username: '@KhomidjonovH',
        userId: OWNER_TG_ID,
        phone: '+998 77 459 77 50',
        channel: 'Hasanboy | Dev',
        picture: 'images/icon.jpg',
        loginAt: new Date().toISOString()
      });
      closeAuthModal();
      showToast('Xush kelibsiz, Hasanboy!', 'Hisobingiz tasdiqlandi. Yangi loyiha qo\'shish va o\'chirish imkoniyati faollashtirildi!');
      const projEl = document.getElementById('projects');
      if (projEl) {
        setTimeout(() => projEl.scrollIntoView({ behavior: 'smooth', block: 'start' }), 250);
      }
    } else {
      // 2. Boshqa hisob (Mehmon)
      const formattedUser = val.startsWith('@') ? val : `@${val}`;
      setGuestAuth({
        role: 'guest',
        isOwner: false,
        username: formattedUser,
        loginAt: new Date().toISOString()
      });
      closeAuthModal();
      showToast('Mehmon sifatida bog\'landingiz', `Siz (${formattedUser}) hisobi bilan kirdingiz. Loyihalarni qo'shish va o'chirish faqat hisob egasiga ochiq.`);
    }
  }

  // Dinamik modal ichidagi hodisalarni boshqarish (Event Delegation)
  if (tgModalDynamicBody) {
    tgModalDynamicBody.addEventListener('click', (e) => {
      // 1. Tekshirish va bog'lash tugmasi
      if (e.target.closest('#tgVerifyAccountBtn')) {
        handleAccountVerification();
        return;
      }

      // 2. Hasanboy hisobini bog'lash (Ega sifatida tasdiqlash)
      if (e.target.closest('#quickLoginAdminBtn') || e.target.closest('.btn-tg-connect-owner')) {
        setAdminAuth({
          role: 'admin',
          isOwner: true,
          name: 'Hasanboy Homidjonov',
          username: '@KhomidjonovH',
          userId: OWNER_TG_ID,
          phone: '+998 77 459 77 50',
          channel: 'Hasanboy | Dev',
          picture: 'images/icon.jpg',
          loginAt: new Date().toISOString()
        });

        closeAuthModal();
        showToast('Xush kelibsiz, Hasanboy!', 'Profilingiz (ID: 7034211289) doimiy bog\'landi! Qaytib kirganingizda ham loyiha qo\'shish va o\'chirish doimiy saqlanadi.');

        const projEl = document.getElementById('projects');
        if (projEl) {
          setTimeout(() => {
            projEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
          }, 250);
        }
        return;
      }

      // 3. Modal ichidagi shortcut tugmalar
      if (e.target.closest('#modalAddProjShortcutBtn')) {
        closeAuthModal();
        openAddProjectModal();
        const projEl = document.getElementById('projects');
        if (projEl) projEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
        return;
      }

      if (e.target.closest('#modalTrashShortcutBtn')) {
        closeAuthModal();
        openTrashModal();
        return;
      }

      // 4. Modal ichidagi Chiqish tugmasi
      if (e.target.closest('#modalLogoutBtn')) {
        clearAdminAuth();
        closeAuthModal();
        showToast('Hisobdan chiqildi', 'Sayt oddiy mehmon ko\'rinishiga qaytarildi.');
        return;
      }

      // 5. Mehmon hisobidan chiqish / boshqa hisobga o'tish
      if (e.target.closest('#modalSwitchAccountBtn')) {
        clearAdminAuth();
        renderAuthModalBody();
        showToast('Chiqildi', 'Boshqa hisob bilan bog\'lanishingiz mumkin.');
        return;
      }
    });
  }

  // Enter tugmasi bosilganda ham hisobni tekshirish
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && e.target && e.target.id === 'tgAccountInput') {
      e.preventDefault();
      handleAccountVerification();
    }
  });



  // Maxfiy ochish usullari (Qulaylik uchun):
  // 1. Logo ustiga ketma-ket 3 marta bosilganda
  const siteLogo = document.querySelector('.logo');
  let logoClickCount = 0;
  let logoClickTimer = null;
  if (siteLogo) {
    siteLogo.addEventListener('click', () => {
      logoClickCount++;
      if (logoClickTimer) clearTimeout(logoClickTimer);
      if (logoClickCount >= 3) {
        logoClickCount = 0;
        openAuthModal();
      } else {
        logoClickTimer = setTimeout(() => {
          logoClickCount = 0;
        }, 1200);
      }
    });
  }

  // 2. Klaviatura kombinatsiyasi: Ctrl + Shift + A
  document.addEventListener('keydown', (e) => {
    if (e.ctrlKey && e.shiftKey && (e.key === 'A' || e.key === 'a')) {
      e.preventDefault();
      openAuthModal();
    }
  });

  // 3. Footer dagi copyright ustiga ikki marta bosilganda
  const footerCopy = document.querySelector('.footer-copy');
  if (footerCopy) {
    footerCopy.addEventListener('dblclick', openAuthModal);
  }

  // 4. URL parametri orqali avtomatik ochish (?admin, ?auth, ?login)
  try {
    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.has('admin') || urlParams.has('auth') || urlParams.has('login')) {
      setTimeout(() => {
        openAuthModal();
      }, 350);
    }
  } catch (e) {}

  // Chiqishni boshqarish (Toolbar, header yoki drawer dan)
  document.addEventListener('click', (e) => {
    if (e.target.closest('#toolbarLogoutBtn') || e.target.closest('#logoutBtn') || e.target.closest('#drawerLogoutBtn')) {
      clearAdminAuth();
      showToast('Hisobdan chiqildi', 'Sayt oddiy mehmon ko\'rinishiga o\'tkazildi.');
    }
  });

  // ====================================================
  // 5. LOYIHALARNI BOSHQARISH (QO'SHISH, O'CHIRISH, SAQLASH)
  // ====================================================
  const projectGrid = document.getElementById('projectGrid');
  const openAddProjectModalBtn = document.getElementById('openAddProjectModalBtn');
  const addProjectModal = document.getElementById('addProjectModal');
  const addProjectModalCloseBtn = document.getElementById('addProjectModalCloseBtn');
  const cancelAddProjectBtn = document.getElementById('cancelAddProjectBtn');
  const addNewProjectForm = document.getElementById('addNewProjectForm');

  // Form inputlari
  const newProjUrl = document.getElementById('newProjUrl');
  const newProjDesc = document.getElementById('newProjDesc');
  const newProjTitle = document.getElementById('newProjTitle');
  const newProjBadge = document.getElementById('newProjBadge');
  const newProjTags = document.getElementById('newProjTags');
  const toggleAdvancedFieldsBtn = document.getElementById('toggleAdvancedFieldsBtn');
  const advancedFieldsBox = document.getElementById('advancedFieldsBox');

  // Preview elementlari
  const prevTitle = document.getElementById('prevTitle');
  const prevBadge = document.getElementById('prevBadge');
  const prevDesc = document.getElementById('prevDesc');
  const prevTags = document.getElementById('prevTags');
  const prevLinkText = document.getElementById('prevLinkText');

  function openAddProjectModal() {
    if (!addProjectModal) return;
    if (addNewProjectForm) addNewProjectForm.reset();
    updateLivePreview();
    addProjectModal.classList.add('is-open');
    addProjectModal.setAttribute('aria-hidden', 'false');
    document.body.classList.add('modal-open');
  }

  function closeAddProjectModal() {
    if (!addProjectModal) return;
    addProjectModal.classList.remove('is-open');
    addProjectModal.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('modal-open');
  }

  if (openAddProjectModalBtn) openAddProjectModalBtn.addEventListener('click', openAddProjectModal);
  if (addProjectModalCloseBtn) addProjectModalCloseBtn.addEventListener('click', closeAddProjectModal);
  if (cancelAddProjectBtn) cancelAddProjectBtn.addEventListener('click', closeAddProjectModal);

  if (addProjectModal) {
    addProjectModal.addEventListener('click', (e) => {
      if (e.target === addProjectModal) closeAddProjectModal();
    });
  }

  if (toggleAdvancedFieldsBtn) {
    toggleAdvancedFieldsBtn.addEventListener('click', () => {
      if (advancedFieldsBox.style.display === 'none') {
        advancedFieldsBox.style.display = 'flex';
        toggleAdvancedFieldsBtn.innerHTML = '<span>Sozlamalarni berkitish</span> ▴';
      } else {
        advancedFieldsBox.style.display = 'none';
        toggleAdvancedFieldsBtn.innerHTML = '<span>Sozlamalarni tahrirlash</span> ▾';
      }
    });
  }

  // SMART AUTO-ANALYSIS ENGINE (Havola va ma'lumotga qarab o'zi tahlil qiladi)
  function analyzeProjectInput(urlText, descText) {
    const url = (urlText || '').trim();
    const desc = (descText || '').trim();
    const lower = (url + ' ' + desc).toLowerCase();

    // 1. Host va domenni ajratish
    let hostName = '';
    let cleanSlug = '';
    try {
      if (url.startsWith('http://') || url.startsWith('https://')) {
        const parsed = new URL(url);
        hostName = parsed.hostname;
        cleanSlug = hostName.split('.')[0];
      } else if (url.includes('.')) {
        cleanSlug = url.split('.')[0].replace(/^https?:\/\//, '');
      }
    } catch (e) {
      cleanSlug = '';
    }

    // Nomni chiroyli shaklga keltirish
    function formatSlug(slug) {
      if (!slug) return '';
      return slug
        .replace(/[-_]+/g, ' ')
        .split(' ')
        .map(w => w.charAt(0).toUpperCase() + w.slice(1))
        .join(' ');
    }

    let detectedTitle = formatSlug(cleanSlug);

    // 2. Toifa va Badge aniqlash
    let detectedBadge = 'Veb Loyiha';
    let detectedBadgeClass = 'badge-web';
    let detectedLinkText = 'Platformani ko\'rish';

    if (lower.includes('telegram') || lower.includes('t.me') || lower.includes('bot') || lower.includes('boti')) {
      detectedBadge = 'Telegram Bot';
      detectedBadgeClass = 'badge-bot';
      detectedLinkText = 'Botni ochish';
      if (!detectedTitle || detectedTitle.length < 3) detectedTitle = 'Telegram Boti';
      else if (!detectedTitle.toLowerCase().includes('bot')) detectedTitle += ' — Telegram Boti';
    } else if (lower.includes('english') || lower.includes('ingliz') || lower.includes('writing') || lower.includes('grammar') || lower.includes('quiz') || lower.includes('test') || lower.includes('sinov')) {
      detectedBadge = lower.includes('test') || lower.includes('quiz') ? 'English & Test Platform' : 'English Learning Platform';
      detectedBadgeClass = 'badge-web';
      if (!detectedTitle || detectedTitle.length < 3) detectedTitle = 'English Learning Platformasi';
      else if (!detectedTitle.toLowerCase().includes('ingliz') && !detectedTitle.toLowerCase().includes('english') && !detectedTitle.toLowerCase().includes('test')) {
        detectedTitle += ' — Ingliz Tili Platformasi';
      }
    } else if (lower.includes('ai') || lower.includes('gemini') || lower.includes('gpt') || lower.includes('saas') || lower.includes('recruitment')) {
      detectedBadge = 'AI & SaaS Platform';
      detectedBadgeClass = 'badge-web';
      if (!detectedTitle) detectedTitle = 'AI Intelligent Platform';
    } else if (lower.includes('github') || lower.includes('repo') || lower.includes('kod') || lower.includes('masalalar')) {
      detectedBadge = 'JavaScript Lab';
      detectedBadgeClass = 'badge-web';
      detectedLinkText = 'GitHub Repozitoriya';
      if (!detectedTitle) detectedTitle = 'Dasturlash Kodlar Hubi';
    } else {
      if (!detectedTitle) detectedTitle = 'Yangi Zamonaviy Loyiha';
    }

    // 3. Teglarni avtomatik aniqlash
    const tagsSet = new Set();

    // Hosting bo'yicha teglar
    if (hostName.includes('onrender.com')) tagsSet.add('Web App');
    if (hostName.includes('base44.app') || lower.includes('base44')) tagsSet.add('Base44');
    if (hostName.includes('netlify.app') || lower.includes('netlify')) tagsSet.add('Netlify');
    if (hostName.includes('github.com') || lower.includes('github')) tagsSet.add('GitHub');
    if (hostName.includes('t.me') || lower.includes('telegram')) tagsSet.add('Telegram API');
    if (hostName.includes('vercel.app') || lower.includes('vercel')) tagsSet.add('Vercel');

    // Mavzu bo'yicha teglar
    if (lower.includes('english') || lower.includes('ingliz')) tagsSet.add('English Learning');
    if (lower.includes('test') || lower.includes('quiz') || lower.includes('sinov')) tagsSet.add('Interactive Quiz');
    if (lower.includes('grammar') || lower.includes('grammatika')) tagsSet.add('Grammar Mastery');
    if (lower.includes('writing') || lower.includes('insho')) tagsSet.add('Writing & Essay');
    if (lower.includes('ai') || lower.includes('gemini')) tagsSet.add('Gemini AI');
    if (lower.includes('python')) tagsSet.add('Python');
    if (lower.includes('javascript') || lower.includes('js')) tagsSet.add('JavaScript');
    if (lower.includes('node') || lower.includes('express')) tagsSet.add('Node.js');
    if (lower.includes('react')) tagsSet.add('React');
    if (lower.includes('html') || lower.includes('css')) tagsSet.add('HTML5 & CSS3');
    if (lower.includes('bot')) tagsSet.add('Automation');
    if (lower.includes('ta\'lim') || lower.includes('edtech')) tagsSet.add('EdTech');
    if (lower.includes('full-stack') || lower.includes('fullstack')) tagsSet.add('Full-Stack');
    if (lower.includes('baza') || lower.includes('sql') || lower.includes('database')) tagsSet.add('Database');

    if (tagsSet.size === 0) {
      tagsSet.add('Web App');
      tagsSet.add('Responsive UI');
    }

    return {
      title: detectedTitle,
      badge: detectedBadge,
      badgeClass: detectedBadgeClass,
      tags: Array.from(tagsSet),
      linkText: detectedLinkText
    };
  }

  function updateLivePreview() {
    const url = newProjUrl ? newProjUrl.value.trim() : '';
    const desc = newProjDesc ? newProjDesc.value.trim() : '';
    const analysis = analyzeProjectInput(url, desc);

    // Agar foydalanuvchi maxsus maydonlarni o'zi kiritmagan bo'lsa, avtomatik to'ldiramiz
    const currentManualTitle = newProjTitle ? newProjTitle.value.trim() : '';
    const currentManualBadge = newProjBadge ? newProjBadge.value.trim() : '';
    const currentManualTags = newProjTags ? newProjTags.value.trim() : '';

    const finalTitle = currentManualTitle || analysis.title || 'Loyiha nomi bu yerda aks etadi';
    const finalBadge = currentManualBadge || analysis.badge;
    const finalDesc = desc || 'Loyiha havolasi, nomi va qisqacha ma\'lumot kiritilganda, ko\'rinish avtomatik shakllanadi.';
    const finalTags = currentManualTags ? currentManualTags.split(',').map(t => t.trim()).filter(Boolean) : analysis.tags;

    if (prevTitle) prevTitle.textContent = finalTitle;
    if (prevBadge) {
      prevBadge.textContent = finalBadge;
      prevBadge.className = `badge-type ${analysis.badgeClass}`;
    }
    if (prevDesc) prevDesc.textContent = finalDesc;
    if (prevLinkText) prevLinkText.textContent = analysis.linkText;

    if (prevTags) {
      prevTags.innerHTML = finalTags.map(t => `<span class="tech-tag">${t}</span>`).join(' ');
    }
  }

  if (newProjUrl) {
    newProjUrl.addEventListener('input', () => {
      const url = newProjUrl.value.trim();
      if (url && newProjTitle && !newProjTitle.value.trim()) {
        const analysis = analyzeProjectInput(url, newProjDesc ? newProjDesc.value : '');
        newProjTitle.value = analysis.title;
      }
      updateLivePreview();
    });
  }
  if (newProjDesc) newProjDesc.addEventListener('input', updateLivePreview);
  if (newProjTitle) newProjTitle.addEventListener('input', updateLivePreview);
  if (newProjBadge) newProjBadge.addEventListener('input', updateLivePreview);
  if (newProjTags) newProjTags.addEventListener('input', updateLivePreview);

  // Kartochkalar ustida "O'chirish" tugmasini ta'minlash
  function ensureDeleteButtonsOnCards() {
    const cards = document.querySelectorAll('.project-card');
    cards.forEach(card => {
      if (card.classList.contains('preview-card')) return;
      const topRow = card.querySelector('.project-card-top');
      if (topRow && !topRow.querySelector('.btn-delete-project')) {
        const delBtn = document.createElement('button');
        delBtn.type = 'button';
        delBtn.className = 'btn-delete-project';
        delBtn.title = 'Loyihani o\'chirish';
        delBtn.innerHTML = `
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <polyline points="3 6 5 6 21 6"></polyline>
            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
          </svg>
          <span>O'chirish</span>
        `;
        topRow.appendChild(delBtn);
      }
    });
  }

  // Umumiy loyihalar sonini va filtr hisoblagichlarini yangilash
  function updateProjectsCount() {
    const statEl = document.getElementById('projectsCountStat');
    if (!projectGrid) return;
    const allCards = Array.from(projectGrid.querySelectorAll('.project-card:not(.preview-card)'));
    const matchingCards = allCards.filter(card => !card.classList.contains('is-filter-hidden'));
    if (statEl) {
      statEl.textContent = `${matchingCards.length} ta loyiha`;
    }
    // Kategoriya hisoblagichlarini yangilash
    const countBadges = document.querySelectorAll('.filter-count[data-count-for]');
    countBadges.forEach(badge => {
      const cat = badge.getAttribute('data-count-for');
      if (cat === 'all') {
        badge.textContent = allCards.length;
      } else {
        badge.textContent = allCards.filter(c => (c.getAttribute('data-category') || 'web') === cat).length;
      }
    });

    // Faqat o'zgargan raqam matnini yangilash (DOM qayta render qilinmaydi!)
    const domDelta = allCards.length - BASE_DOM_PROJECTS;
    const ghDelta = Math.max(0, liveGhRepoCount - BASE_GH_REPOS);
    const computedLiveProjects = Math.max(allCards.length, BASE_LIVE_PROJECTS + domDelta + ghDelta);
    patchTextNodesOnly('.live-projects-count', computedLiveProjects, computedLiveProjects !== liveProjectsCount);
    liveProjectsCount = computedLiveProjects;

    // Netlify havolali yangi qo'shilgan loyihalar sonini ham faqat raqam bo'yicha yangilash
    let customNetlifyAdded = 0;
    try {
      const customList = JSON.parse(localStorage.getItem(CUSTOM_PROJECTS_KEY)) || [];
      customNetlifyAdded = customList.filter(p => (p.link || '').toLowerCase().includes('netlify.app')).length;
    } catch (e) {}
    const computedNetlify = BASE_NETLIFY_PROJECTS + customNetlifyAdded;
    patchTextNodesOnly('.live-netlify-count', computedNetlify, computedNetlify !== liveNetlifyCount);
    liveNetlifyCount = computedNetlify;
  }

  // Yangi loyiha kartochkasining HTML shablonini yasash
  function createProjectCardHtml(proj) {
    const isAuthed = !!getAdminAuth();
    const tagsHtml = (proj.tags || []).map(t => `<span class="tech-tag">${t}</span>`).join('\n            ');
    const deleteBtnHtml = isAuthed ? `
            <button type="button" class="btn-delete-project" title="Loyihani o'chirish">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                <polyline points="3 6 5 6 21 6"></polyline>
                <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
              </svg>
              <span>O'chirish</span>
            </button>` : '';

    return `
        <!-- DYNAMIC PROJECT: ${proj.title} -->
        <article class="project-card just-added" data-project-id="${proj.id}">
          <div class="project-card-top">
            <span class="badge-type ${proj.badgeClass || 'badge-web'}">${proj.badge}</span>
            ${deleteBtnHtml}
          </div>
          <h3 class="project-title">${proj.title}</h3>
          <p class="project-desc">
            <span class="desc-text">${proj.desc}</span>
            <button type="button" class="btn-card-more" aria-label="Batafsil ma'lumot">... batafsil</button>
          </p>
          <div class="tech-tags">
            ${tagsHtml}
          </div>
          <a href="${proj.link}" class="project-link" target="_blank" rel="noopener noreferrer">
            ${proj.linkText} <span aria-hidden="true">↗</span>
          </a>
        </article>
    `;
  }

  // Yangi loyihani saqlash va qo'shish
  if (addNewProjectForm) {
    addNewProjectForm.addEventListener('submit', (e) => {
      e.preventDefault();

      const url = newProjUrl.value.trim();
      const title = (newProjTitle && newProjTitle.value.trim()) || '';
      const desc = newProjDesc.value.trim();

      if (!url || !title || !desc) {
        showToast('Xatolik', 'Iltimos, havola (URL), loyiha nomi va qisqacha ma\'lumotni to\'ldiring.', 'error');
        return;
      }

      const analysis = analyzeProjectInput(url, desc);
      const badge = (newProjBadge && newProjBadge.value.trim()) || analysis.badge;
      const tags = (newProjTags && newProjTags.value.trim())
        ? newProjTags.value.split(',').map(t => t.trim()).filter(Boolean)
        : analysis.tags;

      const newProject = {
        id: `proj-${Date.now()}`,
        title: title,
        badge: badge,
        badgeClass: analysis.badgeClass,
        desc: desc,
        tags: tags,
        link: url,
        linkText: analysis.linkText,
        createdAt: new Date().toISOString()
      };

      // 1. LocalStorage ga yozish
      let customProjects = [];
      try {
        customProjects = JSON.parse(localStorage.getItem(CUSTOM_PROJECTS_KEY)) || [];
      } catch (err) {
        customProjects = [];
      }
      customProjects.unshift(newProject);
      localStorage.setItem(CUSTOM_PROJECTS_KEY, JSON.stringify(customProjects));

      // 2. DOM ga eng boshiga qo'shish
      if (projectGrid) {
        projectGrid.insertAdjacentHTML('afterbegin', createProjectCardHtml(newProject));
      }

      updateProjectsCount();
      closeAddProjectModal();
      showToast('Muvaffaqiyatli qo\'shildi!', `"${newProject.title}" loyihangiz portfolio'ga kiritildi.`);

      // Yangi qo'shilgan kartochkaga silliq scroll qilish
      const justAddedEl = projectGrid?.querySelector(`[data-project-id="${newProject.id}"]`);
      if (justAddedEl) {
        justAddedEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    });
  }

  // ====================================================
  // O'CHIRILGAN LOYIHALAR ARXIVI (RECYCLE BIN) TIZIMI
  // ====================================================
  const trashBadgeCount = document.getElementById('trashBadgeCount');
  const deletedProjectsModal = document.getElementById('deletedProjectsModal');
  const openTrashModalBtn = document.getElementById('openTrashModalBtn');
  const trashModalCloseBtn = document.getElementById('trashModalCloseBtn');
  const closeTrashSecondaryBtn = document.getElementById('closeTrashSecondaryBtn');
  const emptyTrashBtn = document.getElementById('emptyTrashBtn');
  const trashListContainer = document.getElementById('trashListContainer');

  function getDeletedArchive() {
    try {
      const data = localStorage.getItem(TRASH_STORAGE_KEY);
      return data ? JSON.parse(data) : [];
    } catch (e) {
      return [];
    }
  }

  function saveDeletedArchive(archive) {
    localStorage.setItem(TRASH_STORAGE_KEY, JSON.stringify(archive));
    updateTrashCountBadge();
  }

  function updateTrashCountBadge() {
    if (!trashBadgeCount) return;
    const count = getDeletedArchive().length;
    trashBadgeCount.textContent = count;
  }

  function openTrashModal() {
    if (!deletedProjectsModal) return;
    renderTrashList();
    deletedProjectsModal.classList.add('is-open');
    deletedProjectsModal.setAttribute('aria-hidden', 'false');
    document.body.classList.add('modal-open');
  }

  function closeTrashModal() {
    if (!deletedProjectsModal) return;
    deletedProjectsModal.classList.remove('is-open');
    deletedProjectsModal.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('modal-open');
  }

  if (openTrashModalBtn) openTrashModalBtn.addEventListener('click', openTrashModal);
  if (trashModalCloseBtn) trashModalCloseBtn.addEventListener('click', closeTrashModal);
  if (closeTrashSecondaryBtn) closeTrashSecondaryBtn.addEventListener('click', closeTrashModal);

  if (deletedProjectsModal) {
    deletedProjectsModal.addEventListener('click', (e) => {
      if (e.target === deletedProjectsModal) closeTrashModal();
    });
  }

  // O'chirilgan loyihalar ro'yxatini chiqarish
  function renderTrashList() {
    if (!trashListContainer) return;
    const archive = getDeletedArchive();

    if (archive.length === 0) {
      trashListContainer.innerHTML = `
        <div class="trash-empty-state">
          <span class="trash-empty-icon">📂</span>
          <strong>O'chirilgan loyihalar mavjud emas</strong>
          <p>Siz o'chirgan har qanday loyiha nomi va linki bilan bu yerda saqlanadi.</p>
        </div>
      `;
      if (emptyTrashBtn) emptyTrashBtn.style.display = 'none';
      return;
    }

    if (emptyTrashBtn) emptyTrashBtn.style.display = 'inline-flex';

    trashListContainer.innerHTML = archive.map(item => {
      const tagsStr = (item.tags || []).join(', ');
      return `
        <div class="trash-item-card" data-project-id="${item.id}">
          <div class="trash-item-left">
            <span class="badge-type ${item.badgeClass || 'badge-web'}">${item.badge || 'Loyiha'}</span>
            <h4 class="trash-item-title">${item.title}</h4>
            <a href="${item.link}" class="trash-item-link" target="_blank" rel="noopener noreferrer">
              ${item.link} ↗
            </a>
            <div class="trash-item-meta">
              <span>🕒 O'chirilgan: ${item.deletedAt || 'Yaqinda'}</span>
              ${tagsStr ? `<span class="trash-item-tags">🏷️ ${tagsStr}</span>` : ''}
            </div>
          </div>
          <div class="trash-item-actions">
            <button type="button" class="btn-restore-project" data-project-id="${item.id}" title="Loyihani qayta tiklash">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                <polyline points="1 4 1 10 7 10"></polyline>
                <path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10"></path>
              </svg>
              <span>Tiklash</span>
            </button>
          </div>
        </div>
      `;
    }).join('');
  }

  // Tanlangan loyihani qayta tiklash
  function restoreProject(projectId) {
    const archive = getDeletedArchive();
    const item = archive.find(p => p.id === projectId);
    if (!item) return;

    // Arxivdan o'chirish
    const updatedArchive = archive.filter(p => p.id !== projectId);
    saveDeletedArchive(updatedArchive);

    // DOM ga qaytarish
    if (projectGrid) {
      projectGrid.insertAdjacentHTML('afterbegin', createProjectCardHtml(item));
    }

    // Custom project larda saqlash
    try {
      let customProjects = JSON.parse(localStorage.getItem(CUSTOM_PROJECTS_KEY)) || [];
      if (!customProjects.some(p => p.id === item.id)) {
        customProjects.unshift(item);
        localStorage.setItem(CUSTOM_PROJECTS_KEY, JSON.stringify(customProjects));
      }
    } catch (e) {}

    renderTrashList();
    updateProjectsCount();
    showToast('Qayta tiklandi!', `"${item.title}" loyihasi portfolioingizga muvaffaqiyatli qaytarildi.`);

    const restoredEl = projectGrid?.querySelector(`[data-project-id="${item.id}"]`);
    if (restoredEl) {
      restoredEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }

  // Qayta tiklash tugmasini tinglash (Event Delegation)
  document.addEventListener('click', (e) => {
    const restoreBtn = e.target.closest('.btn-restore-project');
    if (!restoreBtn) return;
    e.stopPropagation();

    const projectId = restoreBtn.getAttribute('data-project-id');
    if (projectId) {
      restoreProject(projectId);
    }
  });

  // Arxivni butunlay tozalash
  if (emptyTrashBtn) {
    emptyTrashBtn.addEventListener('click', () => {
      const confirmed = window.confirm('O\'chirilganlar arxivini butunlay tozalamoqchimisiz?');
      if (!confirmed) return;

      saveDeletedArchive([]);
      renderTrashList();
      showToast('Arxiv tozalandi', 'Barcha o\'chirilgan yozuvlar tozalandi.');
    });
  }

  // Loyihani o'chirish va to'liq arxivga saqlash (Event Delegation)
  document.addEventListener('click', (e) => {
    const delBtn = e.target.closest('.btn-delete-project');
    if (!delBtn) return;
    e.stopPropagation();

    // Faqat Hasanboy hisobi orqali ruxsat beriladi
    if (!getAdminAuth()) {
      showToast('Ruxsat yo\'q', 'Loyihani o\'chirish uchun avval tizimga kiring.', 'error');
      return;
    }

    const card = delBtn.closest('.project-card');
    if (!card) return;

    const projectId = card.getAttribute('data-project-id') || `proj-${Date.now()}`;
    const titleEl = card.querySelector('.project-title');
    const badgeEl = card.querySelector('.badge-type');
    const descTextEl = card.querySelector('.desc-text') || card.querySelector('.project-desc');
    const linkEl = card.querySelector('.project-link');
    const tagsEls = card.querySelectorAll('.tech-tag');

    const title = titleEl ? titleEl.textContent.trim() : 'Loyiha';
    const badge = badgeEl ? badgeEl.textContent.trim() : 'Loyiha';
    const badgeClass = badgeEl ? badgeEl.className.replace('badge-type', '').trim() : 'badge-web';
    const desc = descTextEl ? descTextEl.textContent.replace('... batafsil', '').trim() : '';
    const link = linkEl ? linkEl.getAttribute('href') : '#';
    const linkText = linkEl ? linkEl.textContent.replace('↗', '').trim() : 'Platformani ko\'rish';
    const tags = Array.from(tagsEls).map(t => t.textContent.trim());

    const confirmed = window.confirm(`Haqiqatan ham "${title}" loyihasini o'chirmoqchimisiz?\n\n(U "O'chirilganlar" arxiviga nomi va linki bilan saqlanadi va istalgan payt qayta tiklashingiz mumkin)`);
    if (!confirmed) return;

    // Arxivga to'liq ma'lumotlari bilan saqlash
    const archiveItem = {
      id: projectId,
      title: title,
      badge: badge,
      badgeClass: badgeClass,
      desc: desc,
      link: link,
      linkText: linkText,
      tags: tags,
      deletedAt: new Date().toLocaleString('uz-UZ')
    };

    const archive = getDeletedArchive();
    const filteredArchive = archive.filter(p => p.id !== projectId);
    filteredArchive.unshift(archiveItem);
    saveDeletedArchive(filteredArchive);

    // Custom project lardan o'chirish
    try {
      let customProjects = JSON.parse(localStorage.getItem(CUSTOM_PROJECTS_KEY)) || [];
      customProjects = customProjects.filter(p => p.id !== projectId);
      localStorage.setItem(CUSTOM_PROJECTS_KEY, JSON.stringify(customProjects));
    } catch (err) {}

    // Silliq yo'qolish animatsiyasi
    card.style.transition = 'all 0.35s cubic-bezier(0.4, 0, 0.2, 1)';
    card.style.opacity = '0';
    card.style.transform = 'scale(0.85) translateY(15px)';

    setTimeout(() => {
      card.remove();
      updateProjectsCount();
      showToast('Arxivga saqlandi', `"${title}" o'chirildi va nomi & havolasi bilan saqlab qo'yildi.`);
    }, 320);
  });

  // ====================================================
  // 6. AVTOMATIK AKKAUNTNI SOLISHTIRIB TANIB OLISH VA DASTLABKI YUKLASH
  // ====================================================
  function checkAutoAuth() {
    // 1. Agar avvaldan localStorage da saqlangan bo'lsa (bir marta bog'langach, qaytib kirganda ham doimiy saqlanadi)
    if (getAdminAuth()) return;

    // 2. Telegram WebApp orqali ochilgan bo'lsa (ID: 7034211289 yoki username: khomidjonovh)
    try {
      const tgUser = window.Telegram?.WebApp?.initDataUnsafe?.user;
      if (tgUser) {
        const uid = String(tgUser.id || '');
        const uname = (tgUser.username || '').toLowerCase();
        if (uid === OWNER_TG_ID || uname === OWNER_TG_USERNAME) {
          setAdminAuth({
            role: 'admin',
            isOwner: true,
            name: `${tgUser.first_name || 'Hasanboy'} ${tgUser.last_name || ''}`.trim(),
            username: tgUser.username ? `@${tgUser.username}` : '@KhomidjonovH',
            userId: uid || OWNER_TG_ID,
            phone: '+998 77 459 77 50',
            channel: 'Hasanboy | Dev',
            picture: 'images/icon.jpg',
            loginAt: new Date().toISOString()
          });
          return;
        } else {
          setGuestAuth({
            role: 'guest',
            isOwner: false,
            name: `${tgUser.first_name || 'Mehmon'} ${tgUser.last_name || ''}`.trim(),
            username: tgUser.username ? `@${tgUser.username}` : `ID: ${uid}`,
            userId: uid,
            loginAt: new Date().toISOString()
          });
          return;
        }
      }
    } catch (e) {}

    // 3. URL parametrlari orqali tekshirish (?admin, #admin, ?id=7034211289)
    try {
      const urlParams = new URLSearchParams(window.location.search);
      const hash = window.location.hash;
      const paramId = urlParams.get('id');
      const paramUser = (urlParams.get('user') || '').replace('@', '').toLowerCase();
      const hasAdmin = urlParams.has('admin') || hash === '#admin' || hash === '#7034211289';

      if (hasAdmin || paramId === OWNER_TG_ID || paramUser === OWNER_TG_USERNAME) {
        setAdminAuth({
          role: 'admin',
          isOwner: true,
          name: 'Hasanboy Homidjonov',
          username: '@KhomidjonovH',
          userId: OWNER_TG_ID,
          phone: '+998 77 459 77 50',
          channel: 'Hasanboy | Dev',
          picture: 'images/icon.jpg',
          loginAt: new Date().toISOString()
        });
        return;
      } else if (paramUser && paramUser !== OWNER_TG_USERNAME) {
        setGuestAuth({
          role: 'guest',
          isOwner: false,
          username: `@${paramUser}`,
          loginAt: new Date().toISOString()
        });
        return;
      }
    } catch (e) {}
  }

  function initDynamicProjects() {
    checkAutoAuth();
    // 1. Arxivdagi o'chirilgan kartochkalarni DOM dan olib tashlash
    try {
      const archive = getDeletedArchive();
      archive.forEach(item => {
        const el = document.querySelector(`.project-card[data-project-id="${item.id}"]`);
        if (el) el.remove();
      });
    } catch (err) {}

    // 2. Foydalanuvchi qo'shgan maxsus loyihalarni grid ga joylashtirish
    try {
      const customProjects = JSON.parse(localStorage.getItem(CUSTOM_PROJECTS_KEY)) || [];
      const archiveIds = getDeletedArchive().map(p => p.id);
      if (projectGrid && Array.isArray(customProjects)) {
        customProjects.forEach(proj => {
          if (!archiveIds.includes(proj.id) && !projectGrid.querySelector(`[data-project-id="${proj.id}"]`)) {
            projectGrid.insertAdjacentHTML('afterbegin', createProjectCardHtml(proj));
          }
        });
      }
    } catch (err) {}

    updateTrashCountBadge();
    updateProjectsCount();
    updateAuthUI();
  }

  initDynamicProjects();

  // ====================================================
  // 7. "MEN HAQIMDA" HERO TUGMASI
  // ====================================================
  const openAboutBtn = document.getElementById('openAboutModalBtn');

  if (openAboutBtn) {
    openAboutBtn.addEventListener('click', () => {
      openModal({
        title: 'Hasanboy Homidjonov',
        subtitle: 'Full-Stack Developer & Python Bot Mutaxassisi',
        contentHtml: `
          <div class="modal-section-block">
            <span class="section-tag-pill tag-blue">👤 Shaxsiy Ma'lumot</span>
            <h4 class="modal-section-heading">Men haqimda to'liq</h4>
            <p class="modal-paragraph modal-lead">
              Salom! Men Hasanboy — 3 yildan beri zamonaviy dasturlash olamida faol izlanib, toza arxitekturaga ega <strong>Full-Stack veb-platformalar</strong> hamda yuqori yuklamaga bardoshli <strong>Telegram botlar</strong> ishlab chiqib kelmoqdaman.
            </p>
            <p class="modal-paragraph">
              Hozirda <strong>TATU Farg'ona filiali</strong>da Axborot texnologiyalari yo'nalishida ta'lim olmoqdaman, <strong>Najot Ta'lim</strong> akademiyasida IT va dasturlash bo'yicha amaliyot o'taganman hamda <strong>Cambridge</strong> o'quv markazida ingliz tilini (IELTS &amp; General) chuqur o'rganmoqdaman.
            </p>
          </div>

          <div class="modal-section-block">
            <span class="section-tag-pill tag-green"><span class="tg-sticker tg-anim-user">🎓</span> O'qish &amp; Amaliyot</span>
            <h4 class="modal-section-heading">Ta'lim va Professional Tajriba</h4>
            <div class="modal-edu-list">
              <div class="modal-edu-card edu-tatu">
                <span class="edu-card-icon"><span class="tg-sticker tg-anim-user">🎓</span></span>
                <div class="edu-card-info">
                  <strong>TATU Farg'ona filiali</strong>
                  <span class="edu-card-desc">Axborot texnologiyalari (5-semestr talabasi). Dasturiy ta'minot injiniringi va algoritmlar.</span>
                </div>
              </div>
              <div class="modal-edu-card edu-najot">
                <span class="edu-card-icon"><span class="tg-sticker tg-anim-zap">⚡</span></span>
                <div class="edu-card-info">
                  <strong>Najot Ta'lim IT Akademiyasi</strong>
                  <span class="edu-card-desc">Full-Stack veb dasturlash va murakkab loyihalar bo'yicha intensiv ta'lim.</span>
                </div>
              </div>
              <div class="modal-edu-card edu-cambridge">
                <span class="edu-card-icon"><span class="tg-sticker tg-anim-globe">🇬🇧</span></span>
                <div class="edu-card-info">
                  <strong>Cambridge O'quv Markazi</strong>
                  <span class="edu-card-desc">Ingliz tili (Writing, Speaking, Grammar) — xalqaro miqyosdagi EdTech loyihalar bilan ishlash darajasi.</span>
                </div>
              </div>
            </div>
          </div>

          <div class="modal-section-block">
            <span class="section-tag-pill tag-purple"><span class="tg-sticker tg-anim-tools">🛠️</span> Stack &amp; Texnologiyalar</span>
            <h4 class="modal-section-heading">Amaliy Ko'nikmalarim</h4>
            <div class="modal-tech-pills">
              <span class="modal-pill pill-blue">React 19 &amp; Next.js 15</span>
              <span class="modal-pill pill-blue">TypeScript &amp; Vite</span>
              <span class="modal-pill pill-green">Node.js &amp; Express</span>
              <span class="modal-pill pill-blue">Tailwind CSS &amp; UI/UX</span>
              <span class="modal-pill pill-blue">JavaScript (ES6+)</span>
              <span class="modal-pill pill-green">Python (FastAPI &amp; Aiogram)</span>
              <span class="modal-pill pill-green">Telegram Bot API &amp; Gemini AI</span>
              <span class="modal-pill pill-purple">PostgreSQL &amp; MySQL</span>
              <span class="modal-pill pill-purple">Docker, MQTT IoT &amp; REST API</span>
              <span class="modal-pill pill-amber">Git/GitHub (<span class="live-gh-repo-count">${liveGhRepoCount}</span>+ Repo) &amp; Netlify</span>
              <span class="modal-pill pill-amber">Linux VPS &amp; Render Cloud</span>
            </div>
          </div>

          <div class="modal-section-block">
            <h4 class="modal-section-heading"><span class="tg-sticker tg-anim-chart">📄</span> Rasmiy Rezyume (CV)</h4>
            <p class="modal-paragraph">
              Mening to'liq ma'lumotlarim, tajribam va aloqa vositalarim jamlangan rezyumeni PDF formatida yuklab olishingiz mumkin:
            </p>
            <div class="modal-inline-cv">
              <a href="hasanboy.pdf" download class="btn btn-cv" target="_blank">
                <span class="btn-cv-icon">
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                    <polyline points="14 2 14 8 20 8"/>
                    <line x1="12" y1="18" x2="12" y2="12"/>
                    <polyline points="9 15 12 18 15 15"/>
                  </svg>
                </span>
                <span class="btn-cv-content">
                  <span class="btn-cv-title">hasanboy.pdf yuklab olish</span>
                  <span class="btn-cv-tag">PDF • To'liq Rezyume</span>
                </span>
              </a>
            </div>
          </div>
        `,
        primaryBtn: {
          text: "Bot orqali bog'lanish (@hasanboy_dev_bot)",
          url: "https://t.me/hasanboy_dev_bot?start=contact"
        }
      });
    });
  }

  // ====================================================
  // 8. LOYIHALAR BATAFSIL TUGMALARI (EVENT DELEGATION)
  // ====================================================
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('.btn-card-more');
    if (!btn) return;
    e.stopPropagation();

    const card = btn.closest('.project-card');
    if (!card) return;

    const titleEl = card.querySelector('.project-title');
    const badgeEl = card.querySelector('.badge-type');
    const descTextEl = card.querySelector('.desc-text') || card.querySelector('.project-desc');
    const tagsEls = card.querySelectorAll('.tech-tag');
    const linkEl = card.querySelector('.project-link');

    const title = titleEl ? titleEl.textContent.trim() : 'Loyiha ma\'lumoti';
    const badge = badgeEl ? badgeEl.textContent.trim() : 'Loyiha';
    const desc = descTextEl ? descTextEl.textContent.replace('... batafsil', '').trim() : '';
    const linkUrl = linkEl ? linkEl.getAttribute('href') : '#';
    const linkText = linkEl ? linkEl.textContent.replace('↗', '').trim() : 'Platformani ochish';

    let tagsHtml = '';
    tagsEls.forEach(tag => {
      tagsHtml += `<span class="modal-pill pill-blue">${tag.textContent.trim()}</span>`;
    });

    openModal({
      title: title,
      subtitle: `Toifa: ${badge}`,
      contentHtml: `
        <div class="modal-section-block">
          <span class="section-tag-pill tag-blue"><span class="tg-sticker tg-anim-rocket">🚀</span> Loyiha tavsifi</span>
          <p class="modal-paragraph modal-lead">${desc}</p>
        </div>

        <div class="modal-section-block">
          <h4 class="modal-section-heading"><span class="tg-sticker tg-anim-tools">🛠️</span> Ishlatilgan Texnologiyalar</h4>
          <div class="modal-tech-pills">
            ${tagsHtml}
          </div>
        </div>

        <div class="modal-section-block">
          <h4 class="modal-section-heading"><span class="tg-sticker tg-anim-zap">🔗</span> To'g'ridan-to'g'ri havola</h4>
          <p class="modal-paragraph">
            Ushbu loyiha internet tarmog'ida jonli ishlamoqda. Sinab ko'rish uchun quyidagi tugmani bosing:
          </p>
        </div>
      `,
      primaryBtn: {
        text: linkText,
        url: linkUrl
      }
    });
  });

  // ====================================================
  // 9. ESCAPE BILAN BARCHA MODALLARNI YOPISH
  // ====================================================
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (modalOverlay && modalOverlay.classList.contains('is-open')) closeModal();
      if (authModal && authModal.classList.contains('is-open')) closeAuthModal();
      if (addProjectModal && addProjectModal.classList.contains('is-open')) closeAddProjectModal();
      if (deletedProjectsModal && deletedProjectsModal.classList.contains('is-open')) closeTrashModal();
      if (mobileNavDrawer && mobileNavDrawer.classList.contains('is-open')) closeMobileMenu();
    }
  });

  // ====================================================
  // 10. SCROLL VA YUQORIGA QAYTISH TUGMASI
  // ====================================================
  const scrollTopBtn = document.getElementById('scrollToTopBtn');
  const siteHeader = document.getElementById('siteHeader');

  window.addEventListener('scroll', () => {
    const scrollY = window.scrollY;

    if (siteHeader) {
      if (scrollY > 30) {
        siteHeader.classList.add('is-scrolled');
      } else {
        siteHeader.classList.remove('is-scrolled');
      }
    }

    if (scrollTopBtn) {
      if (scrollY > 350) {
        scrollTopBtn.classList.add('is-visible');
      } else {
        scrollTopBtn.classList.remove('is-visible');
      }
    }
  }, { passive: true });

  if (scrollTopBtn) {
    scrollTopBtn.addEventListener('click', () => {
      window.scrollTo({
        top: 0,
        behavior: 'smooth'
      });
    });
  }

  // ====================================================
  // 11. FOOTER SOCIAL LINKS SEQUENTIAL WAVE ANIMATION
  // ====================================================
  function initSequentialSocialWave() {
    const container = document.querySelector('.footer-social-wrap') || document.querySelector('.footer-links');
    if (!container) return;
    const links = Array.from(container.querySelectorAll('.footer-link'));
    if (!links.length) return;

    let currentIdx = 0;
    let isHovered = false;
    let timerId = null;

    function clearAllWave() {
      links.forEach(l => l.classList.remove('is-wave-active'));
    }

    container.addEventListener('mouseenter', () => {
      isHovered = true;
      clearAllWave();
      if (timerId) clearTimeout(timerId);
    });

    container.addEventListener('mouseleave', () => {
      isHovered = false;
      if (timerId) clearTimeout(timerId);
      timerId = setTimeout(triggerNextWave, 600);
    });

    // Har bir tugma faqat YAKKA O'ZI navbati bilan ko'tariladi:
    // Hech qachon ikkita tugma bir vaqtda qimirlamaydi yoki yonmaydi!
    // Tugma ko'tarilganda ichidagi stiker/ikonkasi ham Telegram stikeri kabi o'ynab turadi!
    function triggerNextWave() {
      if (isHovered || document.hidden) {
        clearAllWave();
        timerId = setTimeout(triggerNextWave, 800);
        return;
      }

      // Qat'iy: avval barcha tugmalarni tozalaymiz
      clearAllWave();

      const activeLink = links[currentIdx];
      if (activeLink) {
        activeLink.classList.add('is-wave-active');
      }

      currentIdx = (currentIdx + 1) % links.length;

      // 950ms ko'tarilib nur sochib va ichidagi stikeri o'ynab turgach, sekin 0.3s da joyiga qaytadi
      timerId = setTimeout(() => {
        clearAllWave();
        // 400ms tinch oraliq: barcha tugmalar tinch holatda turadi, so'ng navbatdagi sayt tugmasiga o'tadi
        timerId = setTimeout(triggerNextWave, 400);
      }, 950);
    }

    // Dastlabki start
    timerId = setTimeout(triggerNextWave, 600);
  }

  initSequentialSocialWave();

  // ====================================================
  // 12. 2026 MODERN UX: PROMO RIBBON, SCROLL PROGRESS,
  //     FILTERS, SEARCH, SPOTLIGHT, REVEAL & RESUME MODAL
  // ====================================================

  // 12.1 Top Promo Ribbon yopish
  const topPromoRibbon = document.getElementById('topPromoRibbon');
  const closeTopPromoBtn = document.getElementById('closeTopPromoBtn');
  if (topPromoRibbon && closeTopPromoBtn) {
    if (sessionStorage.getItem('hasanboy_top_promo_closed') === '1') {
      topPromoRibbon.classList.add('is-hidden');
    }
    closeTopPromoBtn.addEventListener('click', () => {
      topPromoRibbon.classList.add('is-hidden');
      sessionStorage.setItem('hasanboy_top_promo_closed', '1');
    });
  }

  // 12.2 Scroll Progress Bar
  const scrollProgressBar = document.getElementById('scrollProgressBar');
  if (scrollProgressBar) {
    window.addEventListener('scroll', () => {
      const docHeight = document.documentElement.scrollHeight - window.innerHeight;
      const percent = docHeight > 0 ? Math.min(100, (window.scrollY / docHeight) * 100) : 0;
      scrollProgressBar.style.width = `${percent}%`;
    }, { passive: true });
  }

  // 12.3 Interactive Project Filters, Live Search & Expand/Collapse
  const filterTabsContainer = document.getElementById('projectFilterTabs');
  const projectSearchInput = document.getElementById('projectSearchInput');
  const projectsEmptyState = document.getElementById('projectsEmptyState');
  const resetProjectsFilterBtn = document.getElementById('resetProjectsFilterBtn');
  const projectsExpandWrap = document.getElementById('projectsExpandWrap');
  const toggleAllProjectsBtn = document.getElementById('toggleAllProjectsBtn');
  const expandProjectsLabel = document.getElementById('expandProjectsLabel');

  const INITIAL_VISIBLE_COUNT = 12;
  let activeCategory = 'all';
  let activeQuery = '';
  let isExpandedAll = false;

  function applyProjectFilters() {
    if (!projectGrid) return;
    const cards = Array.from(projectGrid.querySelectorAll('.project-card:not(.preview-card)'));
    const query = activeQuery.trim().toLowerCase();
    const matched = [];

    cards.forEach(card => {
      const cat = card.getAttribute('data-category') || 'web';
      const text = card.textContent.toLowerCase();
      const catMatch = activeCategory === 'all' || cat === activeCategory;
      const queryMatch = !query || text.includes(query);

      if (catMatch && queryMatch) {
        card.classList.remove('is-filter-hidden');
        matched.push(card);
      } else {
        card.classList.add('is-filter-hidden');
        card.classList.remove('is-collapsed-hidden');
      }
    });

    // Agar "all" va qidiruv bo'sh bo'lsa, dastlabki 12 tani ko'rsatib, qolganini tugma bilan ochamiz
    const shouldCollapse = activeCategory === 'all' && !query && !isExpandedAll && matched.length > INITIAL_VISIBLE_COUNT;

    matched.forEach((card, idx) => {
      if (shouldCollapse && idx >= INITIAL_VISIBLE_COUNT) {
        card.classList.add('is-collapsed-hidden');
      } else {
        card.classList.remove('is-collapsed-hidden');
      }
    });

    if (projectsEmptyState) {
      projectsEmptyState.style.display = matched.length === 0 ? 'block' : 'none';
    }

    if (projectsExpandWrap && toggleAllProjectsBtn && expandProjectsLabel) {
      if (activeCategory === 'all' && !query && matched.length > INITIAL_VISIBLE_COUNT) {
        projectsExpandWrap.style.display = 'flex';
        toggleAllProjectsBtn.classList.toggle('is-expanded', isExpandedAll);
        expandProjectsLabel.textContent = isExpandedAll
          ? "Qisqartirib ko'rsatish"
          : `Barcha ${matched.length} ta loyihani ko'rish`;
      } else {
        projectsExpandWrap.style.display = 'none';
      }
    }

    updateProjectsCount();
  }

  if (filterTabsContainer) {
    filterTabsContainer.addEventListener('click', (e) => {
      const tab = e.target.closest('.filter-tab');
      if (!tab) return;
      activeCategory = tab.getAttribute('data-filter') || 'all';
      filterTabsContainer.querySelectorAll('.filter-tab').forEach(btn => {
        const isAct = btn === tab;
        btn.classList.toggle('is-active', isAct);
        btn.setAttribute('aria-selected', isAct ? 'true' : 'false');
      });
      applyProjectFilters();
    });
  }

  if (projectSearchInput) {
    projectSearchInput.addEventListener('input', () => {
      activeQuery = projectSearchInput.value || '';
      applyProjectFilters();
    });
  }

  if (resetProjectsFilterBtn) {
    resetProjectsFilterBtn.addEventListener('click', () => {
      activeCategory = 'all';
      activeQuery = '';
      if (projectSearchInput) projectSearchInput.value = '';
      if (filterTabsContainer) {
        filterTabsContainer.querySelectorAll('.filter-tab').forEach(btn => {
          const isAll = btn.getAttribute('data-filter') === 'all';
          btn.classList.toggle('is-active', isAll);
          btn.setAttribute('aria-selected', isAll ? 'true' : 'false');
        });
      }
      applyProjectFilters();
    });
  }

  if (toggleAllProjectsBtn) {
    toggleAllProjectsBtn.addEventListener('click', () => {
      isExpandedAll = !isExpandedAll;
      applyProjectFilters();
    });
  }

  applyProjectFilters();

  // 12.4 Cursor Spotlight Glow Effect
  document.addEventListener('mousemove', (e) => {
    const card = e.target.closest('.spotlight-card');
    if (!card) return;
    const rect = card.getBoundingClientRect();
    card.style.setProperty('--spot-x', `${e.clientX - rect.left}px`);
    card.style.setProperty('--spot-y', `${e.clientY - rect.top}px`);
  }, { passive: true });

  // 12.5 Scroll-Reveal & Animated Counters (bulletproof: never leaves tall sections hidden!)
  const revealEls = document.querySelectorAll('.reveal-section');
  function revealVisibleSections() {
    const vh = window.innerHeight || 800;
    revealEls.forEach(el => {
      if (el.classList.contains('is-revealed')) return;
      const rect = el.getBoundingClientRect();
      if (rect.top < vh + 160 && rect.bottom > -120) {
        el.classList.add('is-revealed');
      }
    });
  }
  if ('IntersectionObserver' in window && revealEls.length) {
    const revealObs = new IntersectionObserver((entries, observer) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-revealed');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.01, rootMargin: '160px 0px' });
    revealEls.forEach(el => revealObs.observe(el));
    revealVisibleSections();
    window.addEventListener('scroll', revealVisibleSections, { passive: true });
    window.addEventListener('hashchange', () => setTimeout(revealVisibleSections, 80));
  } else {
    revealEls.forEach(el => el.classList.add('is-revealed'));
  }

  const counterEls = document.querySelectorAll('.milestone-number[data-count-target]');
  if ('IntersectionObserver' in window && counterEls.length) {
    const counterObs = new IntersectionObserver((entries, observer) => {
      entries.forEach(entry => {
        if (!entry.isIntersecting) return;
        const el = entry.target;
        const innerLive = el.querySelector('.live-projects-count, .live-gh-repo-count');
        const target = innerLive
          ? (parseInt(innerLive.textContent, 10) || parseInt(el.getAttribute('data-count-target'), 10))
          : parseInt(el.getAttribute('data-count-target'), 10);
        const suffix = el.getAttribute('data-count-suffix') || '';
        if (isNaN(target)) return;
        const duration = 900;
        const start = performance.now();
        function step(now) {
          const progress = Math.min(1, (now - start) / duration);
          const eased = 1 - Math.pow(1 - progress, 3);
          const val = Math.max(1, Math.round(target * eased));
          if (innerLive) {
            innerLive.textContent = String(val);
          } else {
            el.textContent = `${val}${suffix}`;
          }
          if (progress < 1) requestAnimationFrame(step);
        }
        requestAnimationFrame(step);
        observer.unobserve(el);
      });
    }, { threshold: 0.3 });
    counterEls.forEach(el => counterObs.observe(el));
  }

  // 12.6 Interactive Rezyume (CV) Preview Modal
  const openResumePreviewBtn = document.getElementById('openResumePreviewBtn');
  if (openResumePreviewBtn) {
    openResumePreviewBtn.addEventListener('click', () => {
      openModal({
        title: 'Hasanboy Homidjonov — Rasmiy CV (2026)',
        subtitle: 'Full-Stack • React • TypeScript & Python Bot Engineer',
        contentHtml: `
          <div class="cv-modal-grid">
            <div class="cv-stat-box">
              <strong><span class="live-gh-repo-count">${liveGhRepoCount}</span>+ GitHub Repozitoriy</strong>
              <small>React, TypeScript, JS, Python, MySQL</small>
            </div>
            <div class="cv-stat-box">
              <strong><span class="live-projects-count">${liveProjectsCount}</span>+ Jonli Veb Loyiha</strong>
              <small>Netlify, Render Cloud &amp; Base44</small>
            </div>
            <div class="cv-stat-box">
              <strong>15+ Telegram Bot &amp; AI</strong>
              <small>FileMaster OCR, SmartHR AI, 24/7 VPS</small>
            </div>
            <div class="cv-stat-box">
              <strong>TATU • Najot Ta'lim • Cambridge</strong>
              <small>Software Engineering + English B2/C1</small>
            </div>
          </div>

          <div class="modal-section-block">
            <span class="section-tag-pill tag-blue">🚀 Asosiy Flagman Loyihalar</span>
            <p class="modal-paragraph">
              • <strong>Blogify (React + Vite)</strong> — Public, Auth &amp; Admin panelga ega zamonaviy blog platformasi<br>
              • <strong>SutHACCP IoT</strong> — Next.js 15, React 19, TypeScript, PostgreSQL, MQTT &amp; Docker tizimi<br>
              • <strong>Writing Master AI</strong> — 5D AI insho baholash, Anti-Cheat va Admin panel (React/TS/Node.js)<br>
              • <strong>FileMaster Bot (@zip_pdf_docx_bot)</strong> — PDF/DOCX/ZIP konverter &amp; OCR (24/7 VPS)<br>
              • <strong>LVLexicon Vault (FastAPI/Docker), MAYNOOTH, SmartHR AI &amp; Pre-Intermediate Hub</strong>
            </p>
          </div>

          <div class="modal-section-block">
            <h4 class="modal-section-heading">📞 Aloqa Ma'lumotlari</h4>
            <p class="modal-paragraph">
              Tel: <strong>+998 77 459 77 50</strong> • Telegram: <strong>@KhomidjonovH</strong><br>
              Email: <strong>hasanboy.azizjonovich@gmail.com</strong> • Farg'ona, O'zbekiston
            </p>
          </div>
        `,
        primaryBtn: {
          text: 'CV (hasanboy.pdf) yuklab olish',
          url: 'hasanboy.pdf'
        }
      });
    });
  }

  // ====================================================
  // 13. SURGICAL REAL-TIME GITHUB REPO COUNTER SYNC
  //     Faqat o'zgargan raqam matni (textContent) yangilanadi,
  //     sahifaning qolgan qismi umuman qayta render bo'lmaydi!
  // ====================================================
  try {
    const cachedCount = parseInt(localStorage.getItem(GH_CACHE_KEY), 10);
    if (!isNaN(cachedCount) && cachedCount > 0) {
      liveGhRepoCount = cachedCount;
    }
  } catch (e) {}

  function patchTextNodesOnly(selector, newValue, animate = false) {
    if (typeof newValue !== 'number' || isNaN(newValue) || newValue < 0) return;
    const nextStr = String(newValue);
    document.querySelectorAll(selector).forEach(node => {
      if (node.textContent !== nextStr) {
        node.textContent = nextStr;
        if (animate) {
          node.classList.remove('count-just-updated');
          void node.offsetWidth;
          node.classList.add('count-just-updated');
        }
      }
    });
  }

  function patchRepoCountOnly(newCount, animate = false) {
    if (typeof newCount !== 'number' || isNaN(newCount) || newCount <= 0) return;
    patchTextNodesOnly('.live-gh-repo-count', newCount, animate);
    liveGhRepoCount = newCount;
    updateProjectsCount();
  }

  // Keshdagi so'nggi sonni darhol qo'llash (faqat farq bo'lsa)
  patchRepoCountOnly(liveGhRepoCount, false);

  let lastGhSyncAt = 0;

  async function syncLiveGithubRepoCount(force = false) {
    if (document.hidden) return;
    const now = Date.now();
    if (!force && now - lastGhSyncAt < 30000) return;
    lastGhSyncAt = now;

    try {
      const headers = { Accept: 'application/vnd.github+json' };
      const savedEtag = localStorage.getItem(GH_ETAG_KEY);
      if (savedEtag) headers['If-None-Match'] = savedEtag;

      const res = await fetch(`https://api.github.com/users/${GH_USERNAME}`, {
        method: 'GET',
        headers,
        cache: 'no-store'
      });

      // 304 Not Modified = hech narsa o'zgarmagan, rate-limit sarflanmaydi va DOM ga umuman tegilmaydi
      if (res.status === 304 || !res.ok) return;

      const newEtag = res.headers.get('ETag');
      if (newEtag) {
        try { localStorage.setItem(GH_ETAG_KEY, newEtag); } catch (e) {}
      }

      const data = await res.json();
      if (typeof data.public_repos === 'number' && data.public_repos > 0) {
        const hasChanged = data.public_repos !== liveGhRepoCount;
        try { localStorage.setItem(GH_CACHE_KEY, String(data.public_repos)); } catch (e) {}
        if (hasChanged) {
          patchRepoCountOnly(data.public_repos, true);
        }
      }
    } catch (err) {
      // Tarmoq uzilgan bo'lsa, mavjud son o'zgarishsiz qoladi
    }
  }

  // Ochilganda + har 3 daqiqada + tabga qaytganda fonda tekshirish (ETag bilan 0 limit sarfi)
  syncLiveGithubRepoCount(true);
  setInterval(() => syncLiveGithubRepoCount(false), 180000);
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden) syncLiveGithubRepoCount(false);
  });

  // ==========================================================
  // YANGI YIL 2027 — 60FPS JONLI QOR & TAYMER TIZIMI
  // ==========================================================
  (function initNewYearAtmosphere() {
    const countdownEl = document.getElementById('nyCountdownInline');
    const targetUtcMs = Date.UTC(2026, 11, 31, 19, 0, 0); // 2027-01-01 00:00:00 Toshkent (UTC+5)

    function updateNewYearCountdown() {
      if (!countdownEl) return;
      const diffMs = targetUtcMs - Date.now();
      if (diffMs <= 0) {
        countdownEl.textContent = '🎆 2027-yil muborak!';
        return;
      }
      const totalSec = Math.floor(diffMs / 1000);
      const d = Math.floor(totalSec / 86400);
      const h = Math.floor((totalSec % 86400) / 3600);
      const m = Math.floor((totalSec % 3600) / 60);
      const s = totalSec % 60;
      const pad = n => String(n).padStart(2, '0');
      countdownEl.textContent = `⏳ 2027 gacha: ${d} kun ${pad(h)}:${pad(m)}:${pad(s)}`;
    }
    updateNewYearCountdown();
    setInterval(updateNewYearCountdown, 1000);

    const canvas = document.getElementById('newYearSnowCanvas');
    const toggleBtn = document.getElementById('snowToggleBtn');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const SNOW_PREF_KEY = 'hasanboy_ny_snow_enabled';
    let snowEnabled = true;
    try {
      const saved = localStorage.getItem(SNOW_PREF_KEY);
      if (saved === 'false') snowEnabled = false;
    } catch (e) {}

    let width = window.innerWidth;
    let height = window.innerHeight;
    let dpr = Math.min(window.devicePixelRatio || 1, 2);
    let flakes = [];
    let rafId = null;
    let mouseX = -9999;
    let mouseY = -9999;
    let windPhase = 0;

    function flakeCountForViewport() {
      if (width < 640) return 18;
      if (width < 1024) return 28;
      return 40;
    }

    function createFlake(randomY = true) {
      const depth = Math.random(); // 0 = far, 1 = close
      return {
        x: Math.random() * width,
        y: randomY ? Math.random() * height : -14 - Math.random() * 40,
        r: 2.8 + depth * 3.6,
        speedY: 0.34 + depth * 0.78,
        driftAmp: 0.24 + depth * 0.52,
        driftFreq: 0.007 + Math.random() * 0.011,
        phase: Math.random() * Math.PI * 2,
        opacity: 0.62 + depth * 0.38,
        rot: Math.random() * Math.PI * 2,
        rotSpeed: (Math.random() - 0.5) * 0.015,
        tint: 'rgba(255, 255, 255,'
      };
    }

    function resizeCanvas() {
      width = window.innerWidth;
      height = window.innerHeight;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const targetCount = flakeCountForViewport();
      if (flakes.length < targetCount) {
        while (flakes.length < targetCount) flakes.push(createFlake(true));
      } else if (flakes.length > targetCount) {
        flakes.length = targetCount;
      }
    }

    function drawSnowflake(x, y, r, rot, color) {
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(rot);
      ctx.strokeStyle = color;
      ctx.lineWidth = Math.max(0.7, r * 0.14);
      ctx.lineCap = 'round';
      ctx.beginPath();

      const branchPos = r * 0.58;
      const branchLen = r * 0.34;
      for (let i = 0; i < 6; i++) {
        const a = (i * Math.PI) / 3;
        const cosA = Math.cos(a);
        const sinA = Math.sin(a);

        // Main crystal arm
        ctx.moveTo(0, 0);
        ctx.lineTo(cosA * r, sinA * r);

        // Twin chevron side-branches on each arm
        const bx = cosA * branchPos;
        const by = sinA * branchPos;
        ctx.moveTo(bx, by);
        ctx.lineTo(bx + Math.cos(a + 0.62) * branchLen, by + Math.sin(a + 0.62) * branchLen);
        ctx.moveTo(bx, by);
        ctx.lineTo(bx + Math.cos(a - 0.62) * branchLen, by + Math.sin(a - 0.62) * branchLen);
      }
      ctx.stroke();
      ctx.restore();
    }

    function renderFrame() {
      if (!snowEnabled || document.hidden) {
        rafId = null;
        return;
      }

      ctx.clearRect(0, 0, width, height);
      windPhase += 0.006;
      const globalBreeze = Math.sin(windPhase) * 0.26;

      for (let i = 0; i < flakes.length; i++) {
        const f = flakes[i];
        f.phase += f.driftFreq;
        f.y += f.speedY;
        f.x += Math.sin(f.phase) * f.driftAmp + globalBreeze;

        // Subtle cursor breeze repulsion
        const dx = f.x - mouseX;
        const dy = f.y - mouseY;
        const distSq = dx * dx + dy * dy;
        if (distSq < 9000 && distSq > 1) {
          const dist = Math.sqrt(distSq);
          const push = (1 - dist / 95) * 1.15;
          f.x += (dx / dist) * push;
        }

        if (f.y > height + 20) {
          flakes[i] = createFlake(false);
          continue;
        }
        if (f.x > width + 20) f.x = -16;
        if (f.x < -20) f.x = width + 16;

        const color = `${f.tint}${f.opacity.toFixed(2)})`;
        f.rot += f.rotSpeed;
        drawSnowflake(f.x, f.y, f.r, f.rot, color);
      }

      rafId = requestAnimationFrame(renderFrame);
    }

    function applySnowState() {
      canvas.classList.toggle('is-paused', !snowEnabled);
      if (toggleBtn) {
        toggleBtn.classList.toggle('is-off', !snowEnabled);
        toggleBtn.title = snowEnabled ? "Yangi Yil qorini o'chirish" : 'Yangi Yil qorini yoqish';
      }
      if (snowEnabled && !rafId && !document.hidden) {
        rafId = requestAnimationFrame(renderFrame);
      } else if (!snowEnabled) {
        if (rafId) {
          cancelAnimationFrame(rafId);
          rafId = null;
        }
        ctx.clearRect(0, 0, width, height);
      }
    }

    resizeCanvas();
    window.addEventListener('resize', resizeCanvas, { passive: true });
    window.addEventListener('mousemove', e => {
      mouseX = e.clientX;
      mouseY = e.clientY;
    }, { passive: true });
    window.addEventListener('mouseleave', () => {
      mouseX = -9999;
      mouseY = -9999;
    }, { passive: true });

    document.addEventListener('visibilitychange', () => {
      if (!document.hidden && snowEnabled && !rafId) {
        rafId = requestAnimationFrame(renderFrame);
      }
    });

    if (toggleBtn) {
      toggleBtn.addEventListener('click', () => {
        snowEnabled = !snowEnabled;
        try { localStorage.setItem(SNOW_PREF_KEY, String(snowEnabled)); } catch (e) {}
        applySnowState();
      });
    }

    applySnowState();
  })();
});
