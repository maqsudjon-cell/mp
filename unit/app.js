const appDialog = document.getElementById('app-dialog');
const standaloneMedia = matchMedia('(display-mode: standalone)');
let deferredInstall = null;

function isStandalone() {
  return standaloneMedia.matches || navigator.standalone === true;
}

function isIOS() {
  return /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
}

function updateInstall() {
  const standalone = isStandalone();
  document.documentElement.classList.toggle('is-standalone', standalone);
  document.getElementById('install-app').hidden = standalone;
  document.getElementById('dialog-install').hidden = standalone || !deferredInstall;
  document.getElementById('app-mode').textContent = standalone ? 'Ilova o‘rnatilgan' : 'O‘rnatiladigan ilova';
  const help = document.getElementById('install-help');
  if (standalone) help.textContent = 'Yodla alohida ilova oynasida ishlamoqda.';
  else if (deferredInstall) help.textContent = 'O‘rnatish tugmasini bosing. Yodla alohida ilova oynasida ochiladi.';
  else if (isIOS()) help.textContent = 'Safari’da Ulashish → Bosh ekranga qo‘shishni tanlang.';
  else help.textContent = 'Brauzer menyusidan “Ilovani o‘rnatish” yoki “Bosh ekranga qo‘shish”ni tanlang.';
}

function openDialog() {
  updateInstall();
  if (!appDialog.open) appDialog.showModal ? appDialog.showModal() : appDialog.setAttribute('open', '');
}

function closeDialog() {
  if (appDialog.open && appDialog.close) appDialog.close();
  else appDialog.removeAttribute('open');
}

async function installApp() {
  if (!deferredInstall) return openDialog();
  const promptEvent = deferredInstall;
  deferredInstall = null;
  try {
    await promptEvent.prompt();
    await promptEvent.userChoice;
  } catch {}
  updateInstall();
}

document.getElementById('install-app').addEventListener('click', installApp);
document.getElementById('dialog-install').addEventListener('click', installApp);
document.getElementById('app-info').addEventListener('click', openDialog);
document.getElementById('close-dialog').addEventListener('click', closeDialog);
appDialog.addEventListener('click', event => { if (event.target === appDialog) closeDialog(); });
window.addEventListener('beforeinstallprompt', event => {
  event.preventDefault();
  deferredInstall = event;
  updateInstall();
});
window.addEventListener('appinstalled', () => {
  deferredInstall = null;
  updateInstall();
});

function updateOnline() {
  document.getElementById('app-online').textContent = navigator.onLine ? 'Onlayn' : 'Offline rejim';
  document.getElementById('app-online').classList.toggle('offline', !navigator.onLine);
}
window.addEventListener('online', updateOnline);
window.addEventListener('offline', updateOnline);
if (standaloneMedia.addEventListener) standaloneMedia.addEventListener('change', updateInstall);
else standaloneMedia.addListener(updateInstall);
if ('serviceWorker' in navigator && /^https?:$/.test(location.protocol)) {
  window.addEventListener('load', () => navigator.serviceWorker.register('/unit/sw.js').catch(() => {}));
}
updateOnline();
updateInstall();
