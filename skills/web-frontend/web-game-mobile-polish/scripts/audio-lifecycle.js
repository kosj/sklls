/*
 * audio-lifecycle.js — 페이지가 화면에서 사라지면(앱 전환, 화면 잠금, 다른 탭) 소리를 멈추고,
 * 돌아오면 듣던 소리만 다시 트는 작은 모듈입니다. 빌드 도구 없이 <script>로 넣어 씁니다.
 *
 * 모바일 브라우저는 페이지가 숨겨져도 <audio>와 Web Audio를 스스로 멈추지 않습니다.
 * iOS 사파리는 visibilitychange가 늦거나 빠질 때가 있어 pagehide/pageshow도 함께 듣습니다.
 *
 *   const life = createAudioLifecycle({
 *     tracks:  () => [bgmA, bgmB],          // 관리할 <audio>·<video> 목록 (호출할 때마다 최신 목록)
 *     context: () => audioCtx,               // Web Audio를 쓰면 그 AudioContext (없으면 생략)
 *     shouldResume: a => !a.paused,          // 숨기 직전 어떤 트랙을 돌아와서 다시 틀지 (기본: 재생 중이던 것)
 *     onAway: () => clearTimeout(autoTimer), // 자동 넘김·예약된 효과음 같은 타이머를 멈춤
 *     onBack: () => scheduleAuto(),          // 돌아오면 다시 걸기
 *   });
 *
 *   function sfx(name){ if (life.away) return; ... }      // 소리를 새로 내는 모든 길에 검사를 넣습니다
 *   function fadeTo(track){ if (life.away) return; ... }  // 숨은 사이 타이머가 새 곡을 틀지 않게
 *
 * unlockAudioOnFirstGesture(() => audioCtx) 는 첫 터치·클릭·키 입력에서 AudioContext를 깨웁니다
 * (브라우저는 사용자 조작 전에는 소리를 내지 않습니다).
 */
(function (global) {
  'use strict';

  function createAudioLifecycle(options) {
    var o = Object.assign({
      tracks: function () { return []; },
      context: function () { return null; },
      shouldResume: function (a) { return !a.paused; },
      onAway: function () {},
      onBack: function () {},
    }, options || {});
    var away = false;
    var resumeList = [];
    var ctxWasRunning = false;

    function safe(fn) { try { var p = fn(); if (p && p.catch) p.catch(function () {}); } catch (e) {} }

    function goAway() {
      if (away) return;
      away = true;
      var list = o.tracks() || [];
      resumeList = list.filter(function (a) { return o.shouldResume(a); });
      list.forEach(function (a) { safe(function () { return a.pause(); }); });
      var c = o.context();
      ctxWasRunning = !!(c && c.state === 'running');
      if (ctxWasRunning) safe(function () { return c.suspend(); });
      safe(o.onAway);
    }

    function comeBack() {
      if (!away || document.hidden) return;
      away = false;
      var c = o.context();
      if (c && ctxWasRunning && c.state !== 'running') safe(function () { return c.resume(); });
      resumeList.forEach(function (a) { safe(function () { return a.play(); }); });
      resumeList = [];
      safe(o.onBack);
    }

    function onVisibility() { if (document.hidden) goAway(); else comeBack(); }
    function onPageShow() { if (!document.hidden) comeBack(); }

    document.addEventListener('visibilitychange', onVisibility);
    global.addEventListener('pagehide', goAway);
    global.addEventListener('pageshow', onPageShow);
    if (document.hidden) goAway();

    return {
      get away() { return away; },
      goAway: goAway,
      comeBack: comeBack,
      destroy: function () {
        document.removeEventListener('visibilitychange', onVisibility);
        global.removeEventListener('pagehide', goAway);
        global.removeEventListener('pageshow', onPageShow);
      },
    };
  }

  function unlockAudioOnFirstGesture(getContext, onUnlock) {
    var events = ['pointerdown', 'touchend', 'keydown'];
    function unlock() {
      events.forEach(function (e) { global.removeEventListener(e, unlock, true); });
      var c = getContext && getContext();
      if (c && c.state === 'suspended' && !document.hidden) { try { c.resume(); } catch (e) {} }
      if (onUnlock) { try { onUnlock(); } catch (e) {} }
    }
    events.forEach(function (e) { global.addEventListener(e, unlock, true); });
  }

  global.createAudioLifecycle = createAudioLifecycle;
  global.unlockAudioOnFirstGesture = unlockAudioOnFirstGesture;
})(typeof window !== 'undefined' ? window : this);
