const search = document.getElementById('search');
const menu = document.querySelector('.menu-toggle');
const sidebar = document.getElementById('sidebar');

function setMenu(open) {
  sidebar.classList.toggle('mobile-open', open);
  menu.setAttribute('aria-expanded', String(open));
  menu.setAttribute('aria-label', open ? 'Đóng điều hướng' : 'Mở điều hướng');
}

document.addEventListener('keydown', (event) => {
  if (event.key === '/' && !event.metaKey && !event.ctrlKey &&
      !event.target.closest('input, select, textarea, [contenteditable]')) {
    event.preventDefault();
    search.focus();
  }
  if (event.key === 'Escape' && sidebar.classList.contains('mobile-open')) {
    setMenu(false);
    menu.focus();
  }
});

menu.addEventListener('click', () => setMenu(menu.getAttribute('aria-expanded') === 'false'));
document.querySelector('.period select').addEventListener('change', (event) => event.target.form.requestSubmit());
