"use strict";
/* Original vector pieces, drawn from a slight elevation so the bases
   and bodies read as solid pieces without tilting the board. */
const sculptureForms = {
  K:'<path d="M27 21V13h-8V7h8V2h10v5h8v6h-8v8z"/><path d="M20 29c-5-9 3-15 12-10 9-5 17 1 12 10l-5 11 4 14H21l4-14z"/><ellipse cx="32" cy="39" rx="11" ry="4" class="sheen"/>',
  Q:'<path d="m17 31-6-20 12 9 9-13 9 13 12-9-6 20-8 9 4 14H21l4-14z"/><circle cx="11" cy="10" r="3"/><circle cx="32" cy="6" r="4"/><circle cx="53" cy="10" r="3"/><ellipse cx="32" cy="37" rx="13" ry="4" class="sheen"/>',
  R:'<path d="M13 12h8v7h7v-7h8v7h7v-7h8v16l-8 7 3 19H18l3-19-8-7z"/><path d="M17 27q15 5 30 0" class="detail"/>',
  B:'<path d="M32 6c-2 3-15 13-15 23 0 6 5 9 9 10l-5 15h22l-5-15c4-1 9-4 9-10 0-10-13-20-15-23z"/><circle cx="32" cy="8" r="4"/><path d="m30 30 10-11" class="detail"/><ellipse cx="32" cy="39" rx="11" ry="4" class="sheen"/>',
  N:'<path d="M19 53c1-10 7-12 11-21l-11 5-9-5 10-13 9-5 3-9 7 9c10 2 14 12 14 24l-5 16z"/><path d="M38 17c8 4 12 13 9 31M21 29l7-5" class="detail"/><circle cx="32" cy="22" r="1.7" class="eye"/>',
  P:'<path d="M26 29h12v8c0 7 3 11 7 17H19c4-6 7-10 7-17z"/><circle cx="32" cy="22" r="12"/><ellipse cx="32" cy="35" rx="11" ry="4" class="sheen"/>',
};
function sculptedSymbol(kind) {
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("viewBox","0 0 64 72");
  svg.setAttribute("class","sculpted-symbol");
  svg.dataset.kind=kind;
  svg.innerHTML='<ellipse class="shadow" cx="34" cy="67" rx="24" ry="4"/><g class="material">'
    +sculptureForms[kind]+'<path d="M14 53c0-3 8-6 18-6s18 3 18 6v5c5 1 7 3 7 6v2c-3 6-47 6-50 0v-2c0-3 2-5 7-6z"/>'
    +'<ellipse cx="32" cy="53" rx="18" ry="5" class="sheen"/><path d="M9 63c8 5 38 5 46 0" class="detail"/></g>';
  return svg;
}
