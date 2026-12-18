// 이 작품의 순서표. 숫자는 초가 아니라 '박'이다(film.json의 beat). 가사 한 줄은 대개 8박.
// 장면과 전환의 종류는 lib/scenes.js에 있다. 아래 문구와 사진 이름은 예시다.
const timeline = () => [
  [0, pxLoader({ from: 2000, to: 2026, app: '인연.exe' })],
  [8, title({ text: '우리모임', tag: '2025 ~ 2026', sub: '처음 만난 날부터 지금까지' }), 'flash'],
  [16, pxLawn(), 'cut'],
  [24, depix('table', [.5, .5, 1], [.52, .49, .86], { label: '1차' }), 'cut'],
  [32, twoCards({ left: { photo: 'food', cap: '1차는 역시 회' }, right: { photo: 'duo', cap: '오랜만에 악수' } }), 'band', BLUE],
  [40, full('group1', [.5, .56, .8], [.5, .54, 1], { confetti: 70 }), 'flash'],
  [48, split3([['toast', [.5, .47, .78]], ['food', [.5, .4, .86]], ['table', [.45, .5, .86]]], '건배!'), 'cut'],
  [56, photoText('2026', 'group2', [.5, .5, 1], [.5, .46, .8]), 'band', '#fff'],
  [64, rope(['group2', 'table', 'duo', 'group1', 'food']), 'band', YEL],
  [72, pxSnap(), 'cut'],
  [80, depix('group1', [.5, .56, .96], [.5, .55, .88], { flash: 1 }), 'cut'],
  [88, pile(['food', 'toast', 'table', 'group2', 'duo', 'group1']), 'circle'],
  [96, wall({ start: 'group2', title: '우리모임', sub: '2025 ~ 2026' }), 'flash'],
  [110, ending(['스무 살에 만나 지금까지', '오래된 친구야, 고맙다', '우리모임 2025 ~ 2026']), 'flash'],
  [124, null],
];
