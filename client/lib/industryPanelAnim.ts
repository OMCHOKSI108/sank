export const DESKTOP_LAYERS =
  '.industry-panel_visual-image, .industry-panel_prompt-image, .industry-panel_answer-image';
export const MOBILE_LAYERS = '.industry-panel_visual-mobile';

const PROMPT_DELAY = 450;
const TYPING_DELAY = 650;
const TYPING_TIME = 1100;

export interface PanelState {
  timers: ReturnType<typeof setTimeout>[];
  token: number;
  visible: boolean;
  pending: boolean;
}

export function createPanelController(
  panelStates: WeakMap<HTMLElement, PanelState>,
  compact: MediaQueryList,
  reduced: boolean
) {
  const getState = (panel: HTMLElement): PanelState => {
    let st = panelStates.get(panel);
    if (!st) {
      st = { timers: [], token: 0, visible: true, pending: false };
      panelStates.set(panel, st);
    }
    return st;
  };

  const clearTimers = (st: PanelState) => {
    st.timers.forEach(clearTimeout);
    st.timers = [];
  };

  const later = (st: PanelState, ms: number, fn: () => void) => {
    st.timers.push(setTimeout(fn, ms));
  };

  const layers = (scope: ParentNode) =>
    Array.from(scope.querySelectorAll<HTMLImageElement>(compact.matches ? MOBILE_LAYERS : DESKTOP_LAYERS));

  const imageReady = (img: HTMLImageElement) =>
    new Promise<void>((resolve) => {
      if (img.loading === 'lazy') img.loading = 'eager';
      if (img.complete && img.naturalWidth) {
        if (img.decode) img.decode().then(resolve, resolve);
        else resolve();
        return;
      }
      let settled = false;
      const cleanup = () => {
        clearTimeout(fallbackTimer);
        img.removeEventListener('load', onLoad);
        img.removeEventListener('error', onError);
      };
      const finishResolve = () => {
        if (settled) return;
        settled = true;
        cleanup();
        resolve();
      };
      const onLoad = () => {
        if (settled) return;
        settled = true;
        cleanup();
        if (img.decode) img.decode().then(resolve, resolve);
        else resolve();
      };
      const onError = () => finishResolve();
      img.addEventListener('load', onLoad, { once: true });
      img.addEventListener('error', onError, { once: true });
      const fallbackTimer = setTimeout(finishResolve, 3000);
    });

  const arm = (panel: HTMLElement) => {
    const st = getState(panel);
    clearTimers(st);
    st.token++;
    st.pending = true;
    panel.classList.add('is-ip-reset');
    panel.classList.remove('is-ip-bg', 'is-ip-prompt', 'is-ip-typing', 'is-ip-answer');
    panel.classList.add('is-ip-armed');
    void panel.offsetWidth;
    panel.classList.remove('is-ip-reset');
  };

  const finish = (panel: HTMLElement) => {
    const st = getState(panel);
    clearTimers(st);
    st.token++;
    st.pending = false;
    panel.classList.remove('is-ip-armed', 'is-ip-typing');
    panel.classList.add('is-ip-bg', 'is-ip-prompt', 'is-ip-answer');
  };

  const play = (panel: HTMLElement) => {
    const st = getState(panel);
    st.pending = false;
    const token = st.token;
    const mobile = compact.matches;
    Promise.all(layers(panel).map(imageReady)).then(() => {
      if (token !== st.token) return;
      requestAnimationFrame(() => {
        if (token !== st.token) return;
        panel.classList.add('is-ip-bg');
        if (mobile) return;
        later(st, PROMPT_DELAY, () => {
          panel.classList.add('is-ip-prompt');
          later(st, TYPING_DELAY, () => {
            panel.classList.add('is-ip-typing');
            later(st, TYPING_TIME, () => {
              panel.classList.remove('is-ip-typing');
              panel.classList.add('is-ip-answer');
            });
          });
        });
      });
    });
  };

  const queue = (panel: HTMLElement) => {
    if (reduced) {
      finish(panel);
      return;
    }
    arm(panel);
    if (getState(panel).visible) play(panel);
  };

  const stop = (panel: HTMLElement) => {
    const st = getState(panel);
    clearTimers(st);
    st.token++;
    st.pending = false;
  };

  return { getState, layers, play, queue, stop };
}

export function waitForImageLoad(img: HTMLImageElement): Promise<void> {
  return new Promise((resolve) => {
    if (img.complete) {
      resolve();
      return;
    }
    const onDone = () => {
      img.removeEventListener('load', onDone);
      img.removeEventListener('error', onDone);
      resolve();
    };
    img.addEventListener('load', onDone, { once: true });
    img.addEventListener('error', onDone, { once: true });
  });
}
