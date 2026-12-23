/* WIN WIN storefront upgrades: seller hours, portfolio, and in-store catalogue filters.
   Preview data is stored locally in this browser only. */
(() => {
  if (window.__wwStorefrontUpgradesV1) return;
  window.__wwStorefrontUpgradesV1 = true;

  const $ = (selector, root = document) => root.querySelector(selector);
  const readObject = key => {
    try {
      const value = JSON.parse(localStorage.getItem(key) || '{}');
      return value && typeof value === 'object' && !Array.isArray(value) ? value : {};
    } catch (_) { return {}; }
  };
  const safeImage = value => typeof value === 'string' &&
    (/^data:image\/(jpeg|png|webp);base64,/i.test(value) || /^https:\/\//i.test(value));
  const text = value => String(value ?? '').trim();

  function getWorks(shopId) {
    const all = readObject('ww-portfolio');
    return Array.isArray(all[shopId]) ? all[shopId] : [];
  }
  function saveWorks(shopId, works) {
    const all = readObject('ww-portfolio');
    all[shopId] = works;
    try {
      localStorage.setItem('ww-portfolio', JSON.stringify(all));
      return true;
    } catch (_) { return false; }
  }
  function make(tag, className, value) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (value !== undefined) el.textContent = value;
    return el;
  }

  function shopOpenState(shop) {
    if (!shop.openAt || !shop.closeAt) return { label: 'ساعت کاری ثبت نشده', open: null, hours: '' };
    try {
      const parts = new Intl.DateTimeFormat('en-GB', {
        timeZone: 'Asia/Tehran', weekday: 'short', hour: '2-digit',
        minute: '2-digit', hourCycle: 'h23'
      }).formatToParts(new Date());
      const part = key => parts.find(x => x.type === key)?.value || '';
      const now = `${part('hour')}:${part('minute')}`;
      const friday = part('weekday') === 'Fri';
      const overnight = shop.openAt > shop.closeAt;
      const inHours = overnight
        ? (now >= shop.openAt || now < shop.closeAt)
        : (now >= shop.openAt && now < shop.closeAt);
      const open = !(shop.fridayClosed && friday) && inHours;
      return {
        label: shop.fridayClosed && friday ? 'امروز تعطیل است' : (open ? 'اکنون باز است' : 'اکنون بسته است'),
        open,
        hours: `${shop.openAt} تا ${shop.closeAt}`
      };
    } catch (_) {
      return { label: 'ساعت کاری ثبت شده', open: null, hours: `${shop.openAt} تا ${shop.closeAt}` };
    }
  }

  function renderStoreExtras(shopId) {
    const page = $('#storePage');
    if (!page || page.dataset.store !== shopId) return;
    page.querySelectorAll('.ww-upgrade-store-block').forEach(el => el.remove());

    const shop = (typeof wwGetShopProfile === 'function' && wwGetShopProfile(shopId)) || {};
    const status = shopOpenState(shop);
    const hours = make('section', 'seller-form ww-upgrade-store-block ww-hours-card');
    const head = make('div', 'ww-upgrade-card-head');
    const heading = make('h3', '', 'اطلاعات مراجعه به فروشگاه');
    const badge = make('span', `ww-open-badge ${status.open === true ? 'is-open' : status.open === false ? 'is-closed' : ''}`, status.label);
    head.append(heading, badge);
    hours.append(head);
    if (status.hours) hours.append(make('p', 'note ww-hours-line', `ساعت فعالیت: ${status.hours}`));
    if (shop.fridayClosed) hours.append(make('p', 'note', 'جمعه‌ها تعطیل است.'));
    if (shop.phone || (shop.latitude && shop.longitude)) {
      const actions = make('div', 'ww-upgrade-actions');
      if (shop.phone) {
        const call = make('a', 'btn green', 'تماس با فروشگاه');
        call.href = `tel:${encodeURIComponent(shop.phone)}`;
        actions.append(call);
      }
      if (shop.latitude && shop.longitude) {
        const map = make('a', 'btn light', 'مسیریابی');
        map.href = `https://www.google.com/maps?q=${encodeURIComponent(`${shop.latitude},${shop.longitude}`)}`;
        map.target = '_blank';
        map.rel = 'noopener noreferrer';
        actions.append(map);
      }
      hours.append(actions);
    }

    const firstCard = $('.seller-form', page);
    if (firstCard) page.insertBefore(hours, firstCard);
    else page.append(hours);

    const works = getWorks(shopId);
    if (works.length) {
      const gallery = make('section', 'seller-form ww-upgrade-store-block ww-portfolio-gallery');
      gallery.append(make('h3', '', 'نمونه‌کارهای فروشگاه'));
      gallery.append(make('p', 'note', 'نمونه‌هایی از پروژه‌ها و اجراهای ثبت‌شده توسط فروشگاه.'));
      const grid = make('div', 'ww-portfolio-grid');
      works.forEach(work => {
        const card = make('article', 'ww-portfolio-card');
        const shots = make('div', 'ww-portfolio-shots');
        [['قبل', work.before], ['بعد', work.after]].forEach(([label, source]) => {
          if (!safeImage(source)) return;
          const figure = make('figure');
          const image = make('img');
          image.src = source;
          image.alt = `${text(work.title) || 'نمونه‌کار'} - ${label}`;
          figure.append(image, make('figcaption', '', label));
          shots.append(figure);
        });
        if (shots.children.length) card.append(shots);
        card.append(make('h4', '', text(work.title) || 'نمونه‌کار'));
        const details = [text(work.type), text(work.city)].filter(Boolean).join(' · ');
        if (details) card.append(make('p', 'note', details));
        if (text(work.used)) card.append(make('p', 'note', `کالاهای استفاده‌شده: ${text(work.used)}`));
        grid.append(card);
      });
      gallery.append(grid);
      page.append(gallery);
    }

    const catalogue = $('.seller-form .products', page);
    if (catalogue && !catalogue.dataset.wwEnhanced) {
      catalogue.dataset.wwEnhanced = '1';
      const products = (typeof wwGetProducts === 'function' ? wwGetProducts() : [])
        .filter(p => (p.shopId || (typeof wwCurrentShopId === 'function' ? wwCurrentShopId() : '')) === shopId);
      const cards = Array.from(catalogue.children);
      cards.forEach((card, index) => { card.dataset.wwStoreIndex = String(index); });
      const categories = [...new Set(products.map(p => text(p.category) || 'سایر'))];
      const toolbar = make('div', 'ww-store-filter');
      const search = make('input');
      search.type = 'search';
      search.placeholder = 'جست‌وجو در کالاهای این فروشگاه';
      search.setAttribute('aria-label', 'جست‌وجو در کالاهای این فروشگاه');
      const chips = make('div', 'ww-store-filter-chips');
      let activeCategory = '';
      const apply = () => {
        const query = search.value.trim().toLocaleLowerCase();
        cards.forEach((card, index) => {
          const product = products[index];
          if (!product) return;
          const haystack = [product.name, product.category, product.brand, product.description].map(text).join(' ').toLocaleLowerCase();
          card.hidden = !!((activeCategory && (text(product.category) || 'سایر') !== activeCategory) || (query && !haystack.includes(query)));
        });
      };
      const addChip = category => {
        const button = make('button', category === '' ? 'is-active' : '', category || 'همه');
        button.type = 'button';
        button.addEventListener('click', () => {
          activeCategory = category;
          chips.querySelectorAll('button').forEach(item => item.classList.toggle('is-active', item === button));
          apply();
        });
        chips.append(button);
      };
      addChip(''); categories.forEach(addChip);
      search.addEventListener('input', apply);
      toolbar.append(search, chips);
      catalogue.before(toolbar);
    }
  }

  function compressImage(file) {
    return new Promise(resolve => {
      if (!file) return resolve('');
      if (!/^image\/(jpeg|png|webp)$/i.test(file.type || '')) return resolve('');
      const url = URL.createObjectURL(file);
      const image = new Image();
      image.onload = () => {
        const scale = Math.min(1, 1100 / Math.max(image.width, image.height));
        const canvas = document.createElement('canvas');
        canvas.width = Math.max(1, Math.round(image.width * scale));
        canvas.height = Math.max(1, Math.round(image.height * scale));
        const ctx = canvas.getContext('2d');
        if (!ctx) { URL.revokeObjectURL(url); return resolve(''); }
        ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
        URL.revokeObjectURL(url);
        try { resolve(canvas.toDataURL('image/jpeg', 0.76)); } catch (_) { resolve(''); }
      };
      image.onerror = () => { URL.revokeObjectURL(url); resolve(''); };
      image.src = url;
    });
  }

  function renderSellerPanel(container) {
    if (!container || typeof wwCurrentShopId !== 'function') return;
    $('#wwPortfolioHoursPanel', container)?.remove();
    const shopId = wwCurrentShopId();
    const shop = (typeof wwGetShopProfile === 'function' && wwGetShopProfile(shopId)) || {};
    const section = make('section', 'seller-form ww-hours-editor');
    section.id = 'wwPortfolioHoursPanel';
    section.append(make('h3', '', 'ساعت کاری و نمونه‌کارهای فروشگاه'));
    section.append(make('p', 'note', 'این اطلاعات در ویترین فروشگاه نمایش داده می‌شود. در نسخه فعلی، داده‌ها و تصاویر فقط در همین مرورگر ذخیره می‌شوند.'));
    const hoursGrid = make('div', 'ww-hours-editor-grid');
    const openWrap = make('label', '', 'ساعت باز شدن');
    const open = make('input'); open.type = 'time'; open.value = shop.openAt || ''; openWrap.append(open);
    const closeWrap = make('label', '', 'ساعت بسته شدن');
    const close = make('input'); close.type = 'time'; close.value = shop.closeAt || ''; closeWrap.append(close);
    const fridayWrap = make('label', 'ww-friday-check');
    const friday = make('input'); friday.type = 'checkbox'; friday.checked = !!shop.fridayClosed;
    fridayWrap.append(friday, document.createTextNode(' جمعه تعطیل است'));
    hoursGrid.append(openWrap, closeWrap, fridayWrap);
    const saveHours = make('button', 'btn green', 'ذخیره ساعت کاری'); saveHours.type = 'button';
    const hoursStatus = make('p', 'note ww-inline-status');
    saveHours.addEventListener('click', () => {
      if (!!open.value !== !!close.value) { hoursStatus.textContent = 'برای ثبت ساعت کاری، هر دو زمان باز و بسته شدن را وارد کن.'; return; }
      try {
        wwSaveShopProfile({ ...(wwGetShopProfile(shopId) || {}), shopId, openAt: open.value, closeAt: close.value, fridayClosed: friday.checked });
        hoursStatus.textContent = 'ساعت کاری ذخیره شد.';
      } catch (_) { hoursStatus.textContent = 'ذخیره‌سازی انجام نشد؛ فضای مرورگر را بررسی کن.'; }
    });
    section.append(hoursGrid, saveHours, hoursStatus, make('div', 'ww-upgrade-separator'));
    section.append(make('h3', '', 'افزودن نمونه‌کار'));
    const form = make('div', 'ww-portfolio-form');
    const field = (labelText, control) => { const wrap = make('label', ''); wrap.append(document.createTextNode(labelText), control); return wrap; };
    const title = make('input'); title.placeholder = 'عنوان پروژه';
    const city = make('input'); city.placeholder = 'شهر (اختیاری)';
    const type = make('select'); ['سقف', 'دیوار', 'نما', 'سایر'].forEach(value => type.add(new Option(value, value)));
    const used = make('input'); used.placeholder = 'کالاهای استفاده‌شده (اختیاری)';
    const after = make('input'); after.type = 'file'; after.accept = 'image/jpeg,image/png,image/webp';
    const before = make('input'); before.type = 'file'; before.accept = 'image/jpeg,image/png,image/webp';
    const consentWrap = make('label', 'ww-portfolio-consent');
    const consent = make('input'); consent.type = 'checkbox';
    consentWrap.append(consent, document.createTextNode(' اجازه انتشار این تصویرها را دارم و اطلاعات شخصی افراد را بدون رضایت منتشر نمی‌کنم.'));
    form.append(field('عنوان پروژه', title), field('شهر', city), field('نوع اجرا', type), field('کالاهای استفاده‌شده', used), field('عکس پروژه (بعد از اجرا)', after), field('عکس قبل از اجرا (اختیاری)', before), consentWrap);
    const add = make('button', 'btn green', 'افزودن نمونه‌کار'); add.type = 'button';
    const portfolioStatus = make('p', 'note ww-inline-status');
    add.addEventListener('click', async () => {
      if (!text(title.value) || !after.files?.[0] || !consent.checked) { portfolioStatus.textContent = 'عنوان، عکس بعد از اجرا و تأیید اجازه انتشار لازم است.'; return; }
      const current = getWorks(shopId);
      if (current.length >= 8) { portfolioStatus.textContent = 'برای سبک ماندن ویترین، حداکثر ۸ نمونه‌کار ثبت کن.'; return; }
      add.disabled = true; portfolioStatus.textContent = 'در حال آماده‌سازی تصویرها…';
      const afterImage = await compressImage(after.files[0]);
      const beforeImage = before.files?.[0] ? await compressImage(before.files[0]) : '';
      if (!afterImage || (before.files?.[0] && !beforeImage)) {
        portfolioStatus.textContent = 'تصویر قابل پردازش نیست؛ از JPG، PNG یا WebP استفاده کن.'; add.disabled = false; return;
      }
      const next = [...current, { id: `work-${Date.now()}`, title: text(title.value), city: text(city.value), type: type.value, used: text(used.value), after: afterImage, before: beforeImage }];
      if (saveWorks(shopId, next)) {
        portfolioStatus.textContent = 'نمونه‌کار ذخیره شد و در ویترین قابل مشاهده است.';
        title.value = ''; city.value = ''; used.value = ''; after.value = ''; before.value = ''; consent.checked = false; renderWorksList();
      } else portfolioStatus.textContent = 'فضای ذخیره‌سازی مرورگر کافی نیست؛ تصویر کوچک‌تری انتخاب کن.';
      add.disabled = false;
    });
    form.append(add, portfolioStatus); section.append(form);
    const listHost = make('div', 'ww-portfolio-manage-list');
    const renderWorksList = () => {
      listHost.replaceChildren(); const list = getWorks(shopId);
      if (!list.length) { listHost.append(make('p', 'note', 'هنوز نمونه‌کاری ثبت نشده است.')); return; }
      list.forEach(work => {
        const row = make('div', 'ww-portfolio-manage-row');
        const name = make('b', '', text(work.title) || 'نمونه‌کار');
        const remove = make('button', 'btn light', 'حذف'); remove.type = 'button';
        remove.addEventListener('click', () => {
          if (!confirm('این نمونه‌کار از ویترین حذف شود؟')) return;
          if (saveWorks(shopId, getWorks(shopId).filter(item => item.id !== work.id))) renderWorksList();
          else portfolioStatus.textContent = 'حذف انجام نشد؛ دوباره تلاش کن.';
        });
        row.append(name, remove); listHost.append(row);
      });
    };
    section.append(listHost);
    const preview = make('button', 'btn light', 'مشاهده ویترین من'); preview.type = 'button';
    preview.addEventListener('click', () => { if (typeof wwOpenStore === 'function') wwOpenStore(shopId); });
    section.append(preview); container.append(section); renderWorksList();
  }

  const originalOpenStore = window.wwOpenStore;
  if (typeof originalOpenStore === 'function') {
    window.wwOpenStore = function (shopId) {
      const result = originalOpenStore.apply(this, arguments); renderStoreExtras(String(shopId)); return result;
    };
  }
  const originalDashTab = window.dashTab;
  if (typeof originalDashTab === 'function') {
    window.dashTab = function (tab, button) {
      const result = originalDashTab.apply(this, arguments);
      if (tab === 'profile' && $('#dashboardPage')?.dataset.preview !== 'true') renderSellerPanel($('#dashContent'));
      return result;
    };
  }
  const originalPreviewTab = window.wwSellerPreviewTab;
  if (typeof originalPreviewTab === 'function') {
    window.wwSellerPreviewTab = function (tab, button) {
      const result = originalPreviewTab.apply(this, arguments);
      if (tab === 'profile') renderSellerPanel($('#dashContent'));
      return result;
    };
  }
})();
