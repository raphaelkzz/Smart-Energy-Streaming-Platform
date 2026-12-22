import React from 'react';

// Decorative landscape. The viewBox is anchored at the foot of the login panel.
export function GridScene() {
  return <svg className="grid-scene" aria-hidden="true" viewBox="0 0 800 540" preserveAspectRatio="xMidYMax slice">
    <defs>
      <linearGradient id="sun" x2="0" y2="1">
        <stop stopColor="#fffdeb"/><stop offset="1" stopColor="#ffea9d"/>
      </linearGradient>
      <radialGradient id="haze">
        <stop stopColor="#ffe698"/><stop offset=".55" stopColor="#fff0b2" stopOpacity=".5"/>
        <stop offset="1" stopColor="#fff7be" stopOpacity="0"/>
      </radialGradient>
      <linearGradient id="valley" x2="0.35" y2="1">
        <stop stopColor="#96c79e"/><stop offset="1" stopColor="#278579"/>
      </linearGradient>
      <linearGradient id="ridge" x1="0" y1="1" x2=".93" y2=".4">
        <stop stopColor="#176862"/><stop offset="1" stopColor="#58b38c"/>
      </linearGradient>
      <linearGradient id="water" x2=".9" y2=".1">
        <stop stopColor="#62bda7"/><stop offset=".72" stopColor="#dfedb0"/><stop offset="1" stopColor="#fff1bb"/>
      </linearGradient>
      <linearGradient id="grass" x2="0.95" y2="0.23">
        <stop stopColor="#73b780"/><stop offset="1" stopColor="#cae785"/>
      </linearGradient>
      <linearGradient id="nearby" x2=".3" y2="1">
        <stop stopColor="#115e50"/><stop offset="1" stopColor="#053730"/>
      </linearGradient>
      <linearGradient id="mast"><stop stopColor="#9cccc0"/><stop offset=".54" stopColor="#f2fff3"/><stop offset="1" stopColor="#fffce4"/></linearGradient>
      <g id="rotor">
        <path d="M-6 0 -2 -180H2L6 0Z" fill="url(#mast)"/>
        <g transform="translate(0 -180) rotate(12)" fill="#fffdf2">
          {[0,120,240].map(d=><path key={d} transform={`rotate(${d})`} d="M-1 -1 -4 -18Q-5 -27 -3 -39L2 -108Q4 -112 4 -105L3 -19 1 -1Z"/>)}
          <circle r="6" fill="#c8e0cd"/><circle r="4" fill="#fff"/>
        </g>
      </g>
      <g id="tree"><path d="M0 1 -6 0 -3 -7 -5 -7 -2 -13 -4 -13 0 -25 4 -13 2 -13 5 -7 3 -7 6 0Z"/></g>
      <g id="pylon" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round">
        <path d="M-20 0 -8 -62 -6 -98 0 -136 6 -98 8 -62 20 0 M-20 0 14 -28 -8 -62 7 -81 -6 -98 4 -113M20 0 -14 -28 8 -62 -7 -81 6 -98 -4 -113M-15 -28H15M-8 -62H8"/>
        {[-109,-89,-69].map((y,i)=><path key={y} transform={`translate(0 ${y}) scale(${.76+.14*i} 1)`} d="M-27 0H27L6 -7H-6Z M-27 0V5 M27 0V5"/>)}
      </g>
    </defs>
    <circle cx="572" cy="186" r="255" fill="url(#haze)"/>
    <circle cx="572" cy="186" r="77" fill="url(#sun)"/>
    <path fill="#fffceb" opacity=".65" d="M0 155 Q58 155 76 143 Q108 128 148 145 Q168 153 195 151 Q218 151 238 157H0ZM468 172 Q518 171 543 164 Q578 150 613 164 Q629 171 676 171Z M604 92 Q641 88 675 79 Q705 68 730 80 Q759 88 800 87V94Z"/>
    <path d="M315 103q7 -3 12 5q2 -8 11 -10M349 76q6 -2 10 4q2 -7 8 -8M389 93q5 -2 9 4q1 -6 7 -7" stroke="#3f8673" strokeWidth="2" fill="none" strokeLinecap="round"/>
    <path fill="#a1ceb3" d="M0 212 47 196 96 203 132 190 176 206 266 198 294 208 359 177 401 191 431 186 519 227 643 181 671 186 719 170 800 197V480H0Z"/>
    <path fill="url(#valley)" d="M0 190Q86 193 205 236T385 247Q495 207 550 220T800 192V451H0Z"/>
    <path fill="#438e7d" d="M265 332C393 259 510 269 589 240T800 210V404Z"/>
    <use href="#rotor" transform="translate(755 240) scale(.47)"/>
    <use href="#rotor" transform="translate(679 262) scale(.58)"/>
    <path fill="#237e70" d="M800 216Q690 238 642 265Q580 294 474 285L348 330 800 375Z"/>
    <path fill="url(#ridge)" d="M0 202Q104 193 182 238T366 278Q439 266 515 312L223 361H0Z"/>
    <path fill="url(#water)" d="M0 300H800V513H0Z"/>
    <path stroke="#fffbcb" opacity=".65" strokeWidth="2" d="M385 309h188m-89 7h146m-220 9h92m-38 9h87m-158 8h161m-201 10h93m15 0h23m-130 11h58"/>
    <path fill="#186959" d="M0 261Q139 260 264 302T394 324Q392 332 207 335L0 389Z"/>
    <use href="#rotor" transform="translate(88 291) scale(.66)"/>
    <use href="#rotor" transform="translate(207 324) scale(.99)"/>
    <use href="#rotor" transform="translate(325 344) scale(.47)"/>
    <path fill="url(#grass)" d="M0 276Q122 271 208 316T366 343Q313 362 201 388L0 401Z"/>
    <path fill="#4f9b65" d="M0 285Q70 273 237 341L0 359Z"/>
    <path fill="#408e68" d="M800 277Q677 282 587 312Q570 320 672 332L800 359Z"/>
    <path fill="#226e56" d="M800 323Q737 315 594 341T350 388L254 451 800 405Z"/>
    <path fill="#63a865" d="M800 339Q715 324 585 362L365 404 800 412Z"/>
    <g color="#14574d">
      <use href="#pylon" transform="translate(655 371) scale(1.09)"/>
      <use href="#pylon" transform="translate(505 392) scale(.62)"/>
      <use href="#pylon" transform="translate(423 403) scale(.38)"/>
      <path fill="none" stroke="currentColor" strokeWidth="1.35" d="M830 202Q738 269 633 258Q560 337 492 328Q458 369 415 364L340 410M820 230Q731 289 629 279Q563 349 490 340Q456 377 414 371L340 415M820 256Q715 319 624 301Q563 361 488 352Q456 383 412 379L345 420"/>
    </g>
    <path fill="#165e4f" d="M0 335Q137 281 256 355T490 418L0 531Z"/>
    <path fill="#429667" d="M0 390Q157 269 328 385L495 450 0 499Z"/>
    <path fill="#9ccc6d" d="M0 422C198 302 230 424 477 389S671 332 800 366V520H0Z"/>
    <g stroke="#558e56" strokeWidth="2" opacity=".5" fill="none">
      {Array.from({length:8},(_,i)=><path key={i} transform={`translate(0 ${i*7})`} d="M202 400Q359 423 517 387T832 382"/>)}
    </g>
    <path fill="#216d53" d="M0 368Q142 302 333 400T800 390V540H0Z"/>
    <g fill="#115743">{Array.from({length:58},(_,i)=>
      <use key={i} href="#tree" transform={`translate(${i*15-9} ${388-32*Math.cos(i/7)}) scale(${1.4+.8*Math.sin(i*43)})`}/>)}</g>
    <path fill="url(#nearby)" d="M0 353Q105 328 307 419Q411 464 608 387Q695 347 800 358V540H0Z"/>
    <path fill="#053f36" d="M0 416Q120 386 290 446T800 392V541H0Z"/>
  </svg>;
}
