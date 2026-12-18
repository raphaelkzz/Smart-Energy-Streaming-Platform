import React from 'react';

// Decorative vector landscape, independent of consumption measurements.
export function GridScene() {
  return <svg className="grid-scene" aria-hidden="true" viewBox="0 0 760 358" preserveAspectRatio="xMidYMax slice">
    <defs>
      <linearGradient id="hill" x1="0" y1="0" x2="1" y2="1">
        <stop stopColor="#68b397"/><stop offset="1" stopColor="#295d5d"/>
      </linearGradient>
      <linearGradient id="field" x1="0" y1="0" x2="0.45" y2="1">
        <stop stopColor="#216c65"/><stop offset="1" stopColor="#092e33"/>
      </linearGradient>
      <linearGradient id="sun" x1="0" y1="0" x2="0" y2="1">
        <stop stopColor="#e5ffab"/><stop offset="1" stopColor="#eddd78"/>
      </linearGradient>
      <g id="turbine" fill="#d7f4d9">
        <path d="M-4 0 4 0 1 -100 -1 -100Z"/>
        {[0,120,240].map(d=><path key={d} transform={'rotate('+d+' 0 -100)'} d="M0 -99 -3 -121 3 -163 2 -122Z"/>)}
        <circle cy="-100" r="3.5"/>
      </g>
      <g id="tower" fill="none" stroke="#0a3838" strokeWidth="2.4" strokeLinejoin="round">
        <path d="M-32 0 -11 -86 -9 -140 0 -184 9 -140 11 -86 32 0 M-25 -28 19 -56 -11 -86 10 -113 -9 -140 6 -155 M25 -28 -19 -56 11 -86 -10 -113 9 -140 -6 -155 M-32 0 25 -28H-25L32 0 M-20 -56H20 M-12 -86H12"/>
        {[-150,-124,-98].map((y,i)=><path key={y} transform={'translate(0,'+y+') scale('+(0.8+i*0.14)+' 1)'} d="M-39 0H39L7 -10H-7Z M-39 0V6 M39 0V6"/>)}
      </g>
      <g id="block"><path fill="#104743" d="M0 0V-55H27V0Z"/><path fill="#0c3837" d="M20 0V-55H27V0Z"/>
        <path stroke="#b8e395" strokeWidth="2" d="M4 -49H8M11 -41H15M4 -29H8M11 -21H15M4 -13H8"/></g>
    </defs>
    <circle cx="538" cy="133" r="85" fill="url(#sun)"/>
    {[103,124,149,178,212].map(r=><circle key={r} cx="538" cy="133" r={r} stroke="#d3f8cf" strokeOpacity=".13" fill="none"/>)}
    <path fill="#539889" d="M0 164Q124 120 255 178T510 160Q630 89 760 136V358H0Z"/>
    <use href="#turbine" transform="translate(638 151) scale(.82)"/><use href="#turbine" transform="translate(709 135) scale(.52)"/>
    <path fill="url(#hill)" d="M0 204Q138 133 292 202T539 194T760 142V358H0Z"/>
    <path fill="#2d766d" d="M0 170Q122 182 184 217T477 227T760 230V358H0Z"/>
    <g>{[.42,.62,1.13,.74,.51,1.5,.84,.48,1.07,.9,.54].map((h,i)=><use key={i} href="#block" transform={'translate('+(420+i*27)+' 258) scale(1 '+h+')'}/>)}</g>
    <path fill="#195653" d="M0 258Q120 198 300 241T565 247T760 235V358H0Z"/>
    <use href="#tower" transform="translate(157 254) scale(1.16)"/><use href="#tower" transform="translate(367 269) scale(.73)"/>
    <g fill="none" stroke="#0a3838" strokeWidth="1.4">
      <path d="M-30 34Q52 102 121 87Q236 189 344 164Q491 275 781 190 M-25 67Q41 127 115 117Q231 211 340 183Q516 304 781 219 M-15 112Q33 154 108 147Q230 236 336 202Q494 323 781 248"/>
    </g>
    <path fill="url(#field)" d="M0 228Q82 214 229 253T520 288T760 240V358H0Z"/>
    <g fill="none" stroke="#87bfa4" opacity=".26">{Array.from({length:9},(_,i)=>
      <path key={i} transform={'translate(0,'+(i*10)+')'} d="M0 248Q160 280 300 301T580 302T760 268"/>)}</g>
  </svg>;
}
