document.addEventListener('DOMContentLoaded', function () {
  var sidebar = document.getElementById('sidebar');
  var toggle = document.getElementById('menuToggle');
  if (toggle && sidebar) {
    toggle.addEventListener('click', function (e) { e.stopPropagation(); sidebar.classList.toggle('open'); });
    document.addEventListener('click', function (e) {
      if (sidebar.classList.contains('open') && !sidebar.contains(e.target)) sidebar.classList.remove('open');
    });
  }
  // confirm dialogs for destructive actions
  document.querySelectorAll('form[data-confirm]').forEach(function (f) {
    f.addEventListener('submit', function (e) { if (!confirm(f.dataset.confirm)) e.preventDefault(); });
  });
  // auto-dismiss success alerts
  setTimeout(function () {
    document.querySelectorAll('.alert-success').forEach(function (a) {
      if (window.bootstrap) { try { bootstrap.Alert.getOrCreateInstance(a).close(); } catch (e) {} }
    });
  }, 6000);
});
