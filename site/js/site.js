/* savannahga-realtor.com: shared behavior for every page (menu, header, floating call button, reveal on scroll) */
(function () {
  var menu = document.getElementById('menu'), openB = document.getElementById('mopen'), closeB = document.getElementById('mclose');
  function setMenu(on) {
    menu.classList.toggle('is-open', on);
    openB.setAttribute('aria-expanded', on ? 'true' : 'false');
    document.body.style.overflow = on ? 'hidden' : '';
    (on ? closeB : openB).focus();
  }
  if (menu && openB && closeB) {
    openB.addEventListener('click', function () { setMenu(true); });
    closeB.addEventListener('click', function () { setMenu(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && menu.classList.contains('is-open')) setMenu(false); });
  }

  var top = document.getElementById('top');
  function onScroll() { if (top) top.classList.toggle('solid', window.scrollY > 40); }
  onScroll(); window.addEventListener('scroll', onScroll, { passive: true });

  var fcall = document.getElementById('fcall');
  var watched = [].slice.call(document.querySelectorAll('[data-hero],[data-endcta],.foot'));
  if ('IntersectionObserver' in window) {
    var reveal = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); reveal.unobserve(e.target); } });
    }, { rootMargin: '0px 0px -8% 0px' });
    [].forEach.call(document.querySelectorAll('.up'), function (el) { reveal.observe(el); });

    if (fcall && watched.length) {
      var vis = new Map();
      var watch = new IntersectionObserver(function (es) {
        es.forEach(function (e) { vis.set(e.target, e.isIntersecting); });
        var anyVisible = false; vis.forEach(function (v) { if (v) anyVisible = true; });
        fcall.classList.toggle('on', !anyVisible);
      });
      watched.forEach(function (el) { vis.set(el, true); watch.observe(el); });
    }
  } else {
    [].forEach.call(document.querySelectorAll('.up'), function (el) { el.classList.add('in'); });
    if (fcall) fcall.classList.add('on');
  }
})();
