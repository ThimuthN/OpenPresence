// Original vector characters. Shared mouth coordinates and animation class contract.
const orbit=`<defs><radialGradient id="orbShell" cx=".28" cy=".2" r=".85"><stop stop-color="#f0efff"/><stop offset=".4" stop-color="#b1a9e5"/><stop offset="1" stop-color="#504878"/></radialGradient></defs><ellipse cx="180" cy="305" rx="75" ry="12" fill="#151125" opacity=".4"/><g class="float"><g class="head"><circle cx="180" cy="166" r="105" fill="url(#orbShell)"/><ellipse cx="180" cy="169" rx="80" ry="65" fill="#2b293e"/><path d="M125 126 Q180 100 235 126" stroke="#e8e2ff" opacity=".2" fill="none" stroke-width="4" stroke-linecap="round"/><g class="eyes" fill="var(--accent)"><ellipse cx="140" cy="151" rx="12" ry="15"/><ellipse cx="220" cy="151" rx="12" ry="15"/></g><path id="mouth" d="M166 184 Q180 193 194 184" stroke="var(--accent)" fill="none" stroke-width="5" stroke-linecap="round"/></g><ellipse cx="180" cy="170" rx="153" ry="42" transform="rotate(-20 180 170)" fill="none" stroke="#ddd1ff" opacity=".55" stroke-width="3"/></g>`;
const miso=`<defs><linearGradient id="foxPaint" x2="0" y2="1"><stop stop-color="#ffdaa0"/><stop offset="1" stop-color="#ce845b"/></linearGradient></defs><ellipse cx="180" cy="305" rx="72" ry="10" fill="#211c19" opacity=".4"/><g class="float"><g class="body"><path d="M131 240 Q180 220 229 240 L215 279 Q180 298 145 279Z" fill="url(#foxPaint)"/><ellipse cx="180" cy="263" rx="24" ry="18" fill="#f9ebce"/></g><g class="head"><path d="M83 139 L70 44 Q78 35 153 87 L207 87 Q282 35 290 44 L277 139 Q305 216 180 247 Q55 216 83 139Z" fill="url(#foxPaint)"/><path d="M82 58 L140 95 90 112Z M278 58 L220 95 270 112Z" fill="#a86a70"/><path d="M80 178 Q140 151 180 206 Q220 151 280 178 Q267 229 180 247 Q93 229 80 178Z" fill="#fff0d5"/><g class="eyes" fill="#4d3833"><ellipse cx="133" cy="142" rx="12" ry="17"/><ellipse cx="227" cy="142" rx="12" ry="17"/><circle cx="129" cy="137" r="3" fill="white"/><circle cx="223" cy="137" r="3" fill="white"/></g><path d="M172 169 Q180 164 188 169 Q180 179 172 169Z" fill="#4d3833"/><path id="mouth" d="M166 184 Q180 193 194 184" stroke="#4d3833" fill="none" stroke-width="4" stroke-linecap="round"/></g></g>`;
const sage=`<defs>
  <linearGradient id="sageSkin" x1="0" y1="0" x2="1" y2=".85"><stop stop-color="#f5c5a3"/><stop offset=".55" stop-color="#d8a17e"/><stop offset="1" stop-color="#ad7157"/></linearGradient>
  <linearGradient id="sageHair" x1=".15" y1="0" x2=".8" y2="1"><stop stop-color="#3e3a38"/><stop offset="1" stop-color="#212529"/></linearGradient>
  <linearGradient id="sageCoat" x1="0" y1="0" x2=".85" y2="1"><stop stop-color="#535c68"/><stop offset="1" stop-color="#26313b"/></linearGradient>
  <radialGradient id="sageCheek"><stop stop-color="#bb645c" stop-opacity=".25"/><stop offset="1" stop-color="#bb645c" stop-opacity="0"/></radialGradient>
</defs>
<ellipse cx="180" cy="322" rx="115" ry="9" fill="#111c27" opacity=".35"/>
<g class="float">
  <g class="body">
    <path d="M151 209 L151 239 Q128 247 104 249 Q65 258 54 318 L306 318 Q293 261 255 250 L208 239 L208 210 Z" fill="url(#sageSkin)"/>
    <path d="M151 223 Q180 244 208 222 L208 241 Q180 253 151 240Z" fill="#99634d" opacity=".42"/>
    <path d="M133 243 Q180 276 226 243 L255 252 Q290 262 307 318 H53 Q63 263 104 252Z" fill="url(#sageCoat)"/>
    <path d="M152 240 Q180 255 208 240 L218 318 H142Z" fill="#e2ded0"/>
    <path d="M133 243 L108 265 L142 280 L121 294 L145 318 H166 L147 247Z M226 243 L252 265 L218 280 L238 294 L215 318 H194 L213 247Z" fill="#73808a" opacity=".64"/>
    <path d="M84 286 L78 318 M276 286 L282 318" stroke="#202a33" stroke-width="2" fill="none" opacity=".7"/>
    <path d="M237 284 h24" stroke="var(--accent)" stroke-width="3" stroke-linecap="round"/>
    <path d="M177 257 L177 318" stroke="#c9c7bc" stroke-width="1.5"/>
  </g>
  <g class="head">
    <path d="M112 137 Q94 128 96 151 Q98 173 118 175 L242 175 Q261 170 262 151 Q264 129 246 137Z" fill="url(#sageSkin)"/>
    <path d="M105 147 Q114 142 118 156 M255 147 Q246 142 242 156" stroke="#9d6753" stroke-width="2" fill="none" stroke-linecap="round"/>
    <path d="M114 103 Q114 57 180 57 Q245 57 246 110 L241 171 Q234 204 205 224 Q180 238 155 224 Q126 206 119 175 Z" fill="url(#sageSkin)"/>
    <ellipse cx="139" cy="173" rx="21" ry="12" fill="url(#sageCheek)"/><ellipse cx="222" cy="173" rx="21" ry="12" fill="url(#sageCheek)"/>
    <path d="M114 148 Q103 134 106 96 Q109 65 139 49 Q163 31 203 45 Q241 51 253 87 Q259 117 246 144 L239 109 Q219 95 209 76 Q186 110 126 112 L120 147Z" fill="url(#sageHair)"/>
    <path d="M117 92 Q128 57 171 51 Q197 45 221 63 M123 102 Q165 93 192 68 M215 65 Q242 83 243 111" fill="none" stroke="#716158" stroke-width="2.3" opacity=".6" stroke-linecap="round"/>
    <g class="brows" stroke="#4b3630" stroke-width="3.6" stroke-linecap="round" fill="none"><path d="M132 132 Q146 125 160 130"/><path d="M200 130 Q214 125 228 132"/></g>
    <g class="eyes">
      <path d="M130 146 Q146 134 163 146 Q146 157 130 146Z M197 146 Q214 134 230 146 Q214 157 197 146Z" fill="#f8e6d8"/>
      <circle cx="147" cy="146" r="6.5" fill="#54736c"/><circle cx="213" cy="146" r="6.5" fill="#54736c"/>
      <circle cx="147" cy="146" r="3.2" fill="#283336"/><circle cx="213" cy="146" r="3.2" fill="#283336"/>
      <circle cx="145" cy="144" r="1.6" fill="#fff8ee"/><circle cx="211" cy="144" r="1.6" fill="#fff8ee"/>
      <path d="M130 146 Q146 134 163 146 M197 146 Q214 134 230 146" fill="none" stroke="#63443b" stroke-width="1.8" stroke-linecap="round"/>
    </g>
    <path d="M179 149 Q178 160 173 169 Q180 173 187 169" fill="none" stroke="#a66f58" stroke-width="1.7" stroke-linecap="round"/>
    <path d="M162 183 Q180 178 198 183" fill="none" stroke="#b97769" stroke-width="1.7" stroke-linecap="round"/>
    <path id="mouth" class="mouth" d="M166 184 Q180 193 194 184" fill="none" stroke="#79443f" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>
    <path d="M169 202 Q180 207 191 202" fill="none" stroke="#aa775f" stroke-width="1.1" opacity=".5"/>
    <circle cx="104" cy="166" r="3.5" fill="#d4b47f"/>
  </g>
</g>`;
const nova=`<defs>
  <radialGradient id="pearl" cx=".32" cy=".18" r=".85"><stop stop-color="#fffef7"/><stop offset=".49" stop-color="#f3f2ec"/><stop offset=".78" stop-color="#c4c8e2"/><stop offset=".94" stop-color="#878ab0"/><stop offset="1" stop-color="#d9e9ff"/></radialGradient>
  <linearGradient id="rim" x2=".28" y2="1"><stop stop-color="#8186a4"/><stop offset=".48" stop-color="#d0d9ff"/><stop offset="1" stop-color="#fcffff"/></linearGradient>
  <radialGradient id="visor" cx=".52" cy=".95" r=".95"><stop stop-color="#354273"/><stop offset=".57" stop-color="#161c39"/><stop offset=".86" stop-color="#101329"/><stop offset="1" stop-color="#282d4b"/></radialGradient>
  <linearGradient id="copper" x2=".65" y2="1"><stop stop-color="#fff2c8"/><stop offset=".46" stop-color="#ffb675"/><stop offset=".81" stop-color="#de624e"/><stop offset="1" stop-color="#ffad83"/></linearGradient>
  <radialGradient id="aura"><stop stop-color="var(--accent)" stop-opacity=".42"/><stop offset="1" stop-color="var(--accent)" stop-opacity="0"/></radialGradient>
  <radialGradient id="shadow"><stop stop-color="#101225" stop-opacity=".55"/><stop offset="1" stop-color="#111329" stop-opacity="0"/></radialGradient>
</defs>
<ellipse cx="180" cy="319" rx="91" ry="14" fill="url(#shadow)"/>
<g class="float">
 <g class="body">
  <path d="M139 215 Q180 204 221 215 C252 278 220 299 180 299 S108 278 139 215" fill="url(#pearl)"/>
  <path d="M134 232 Q180 254 226 232 L225 241 Q180 264 135 241Z" fill="#494c74" opacity=".55"/>
  <circle cx="180" cy="269" r="13" fill="url(#rim)"/><circle cx="180" cy="269" r="10" fill="#2a3051"/>
  <path d="M180 261Q181 268 188 269Q181 270 180 277Q179 270 172 269Q179 268 180 261" fill="var(--accent)"/>
  <g class="arm-left"><ellipse cx="108" cy="255" rx="16" ry="29" transform="rotate(30 108 255)" fill="url(#pearl)"/></g>
  <g class="arm-right"><ellipse cx="252" cy="255" rx="16" ry="29" transform="rotate(-30 252 255)" fill="url(#pearl)"/></g>
 </g>
 <g class="head">
  <path d="M190 72Q196 43 220 40" stroke="#d4d7ea" stroke-width="6" fill="none"/>
  <g class="beacon"><circle cx="222" cy="39" r="13" fill="url(#copper)"/><ellipse cx="219" cy="34" rx="5" ry="3" fill="#fff8e1"/></g>
  <rect x="53" y="125" width="254" height="63" rx="26" fill="url(#copper)"/>
  <path d="M180 56C262 56 291 90 291 157C291 222 253 240 180 240S69 222 69 157C69 90 98 56 180 56" fill="url(#pearl)" stroke="#e3e7ff" stroke-width="1.3"/>
  <path d="M180 82C250 82 272 105 272 158S242 221 180 221S88 211 88 158S110 82 180 82" fill="url(#visor)" stroke="url(#rim)" stroke-width="5"/>
  <path d="M108 124Q119 91 189 95" fill="none" stroke="#c8d5ff" opacity=".2" stroke-linecap="round" stroke-width="4"/>
  <g class="gaze">
   <g class="eyes" fill="var(--accent)">
    <ellipse cx="141" cy="150" rx="38" ry="44" fill="url(#aura)"/><ellipse cx="219" cy="150" rx="38" ry="44" fill="url(#aura)"/>
    <rect x="130" y="131" width="22" height="38" rx="11"/><rect x="208" y="131" width="22" height="38" rx="11"/>
    <g fill="white"><circle cx="138" cy="139" r="4"/><circle cx="216" cy="139" r="4"/></g>
   </g>
   <g stroke="#ff9997" stroke-width="4" stroke-linecap="round" opacity=".82"><path d="M117 177l-2 4m9-4-2 4m9-4-2 4M231 177l-2 4m9-4-2 4m9-4-2 4"/></g>
   <path id="mouth" d="M166 184Q180 196 194 184" fill="none" stroke="var(--accent)" stroke-width="4.5" stroke-linecap="round"/>
  </g>
 </g>
</g>`;
// Versioned portrait code: complexion, cut, hair, jacket, glasses.
// Only palette entries and fixed paths enter the SVG, never profile text.
function portrait(code){
  if(typeof code!=='string'||!/^p1-[0-4][0-2][0-3][0-3][01][01]$/.test(code))return '';
  const [tone,cut,color,outfit,specs,beard]=Array.from(code.slice(3),Number);
  const [light,skin,shadow]=[
    ['#ffede1','#f6c4a9','#b66755'],['#ffe2bc','#e8a47d','#994e41'],
    ['#f9c490','#c47b55','#773433'],['#d59164','#965436','#54232a'],
    ['#ad6a4a','#713a2c','#381724']
  ][tone];
  const [hair,shine]=[['#171526','#514056'],['#421f26','#975244'],['#803e28','#e68c4e'],['#88573a','#ffe4a0']][color];
  const [cloth,edge]=[['#423b90','#b2adff'],['#104d53','#7adcc7'],['#993542','#ff9971'],['#222534','#757e98']][outfit];
  const back=[
    'M112 99C83 170 113 219 73 248Q177 290 285 236C244 197 284 106 236 62Z',
    'M109 106Q92 175 120 208L243 208Q269 171 247 87Z',
    'M113 154Q83 76 136 46Q228 5 253 91L240 159Z'
  ][cut];
  const fringe=[
    'M116 157Q81 58 161 36Q224 21 245 74Q259 111 242 147Q240 91 198 73C180 111 119 91 116 157',
    'M111 156C76 69 126 23 182 35C241 21 276 93 246 163Q235 114 213 91L219 111Q190 110 167 78L181 106Q125 89 111 156',
    'M115 151L102 107Q86 85 107 72Q96 46 127 45Q135 18 165 32Q196 10 215 39Q247 36 247 65Q275 84 244 145L235 114Q230 95 211 84Q181 105 133 93Z'
  ][cut];
  const pair=part=>part+'<g transform="translate(360 0) scale(-1 1)">'+part+'</g>';
  return `<defs>
  <radialGradient id="skin" cx=".43" cy=".41" r=".6"><stop stop-color="${light}"/><stop offset=".72" stop-color="${skin}"/><stop offset="1" stop-color="${shadow}"/></radialGradient>
  <radialGradient id="rouge"><stop stop-color="#e34842" stop-opacity=".46"/><stop offset="1" stop-color="#e34842" stop-opacity="0"/></radialGradient>
  <linearGradient id="neck" x2=".2" y2="1"><stop offset=".34" stop-color="${shadow}"/><stop offset="1" stop-color="${skin}"/></linearGradient>
  <linearGradient id="locks" x2=".25" y2="1"><stop stop-color="${hair}"/><stop offset=".38" stop-color="${shine}"/><stop offset=".78" stop-color="${hair}"/></linearGradient>
  <linearGradient id="cloth" x2=".4" y2="1"><stop stop-color="${edge}"/><stop offset="1" stop-color="${cloth}"/></linearGradient>
  <clipPath id="bust"><circle cx="180" cy="183" r="157"/></clipPath></defs>
  <g class="portrait">
  <path fill="${hair}" d="${back}"/>
  <g clip-path="url(#bust)">
  <path fill="url(#neck)" d="M154 180L151 219Q149 231 112 242L180 305L250 241Q211 232 209 219L206 180Z"/>
  <path fill="#fffbef" d="M133 235Q180 278 227 235L231 345H130Z"/>
  <path fill="url(#cloth)" d="M149 218L180 343L211 218C255 249 298 225 308 345H52C62 225 105 249 149 218"/>
  ${pair(`<path fill="${cloth}" opacity=".56" d="M148 215L102 260L126 267L113 274L180 346Z"/><path fill="url(#cloth)" d="M148 215L106 255L133 263L119 272L180 343Z"/><path stroke="${edge}" fill="none" d="M110 255L133 263L119 272L154 311"/>`)}
  </g>
  <g class="head">
  ${pair(`<ellipse cx="119" cy="150" rx="12" ry="18" fill="${skin}"/><path d="M112 149Q115 134 121 158" fill="${shadow}"/><circle cx="115" cy="166" r="4.3" fill="#ffd17c"/><circle cx="114" cy="165" r="2" fill="white"/>`)}
  <path fill="url(#skin)" d="M180 53C118 53 108 99 121 159C124 181 159 213 180 213S236 181 239 159C252 99 242 53 180 53"/>
  ${pair(`<ellipse cx="141" cy="159" rx="24" ry="14" fill="url(#rouge)"/><path d="M130 132Q146 113 165 133Q145 119 130 132" fill="${shadow}" opacity=".46"/>`)}
  <g class="brows" fill="${hair}">${pair('<path d="M127 125Q136 112 164 120Q169 127 159 124Q142 118 127 125"/>')}</g>
  <g class="eyes">
  ${pair('<path fill="#fff6ed" d="M130 139Q147 122 163 140Q150 152 130 139"/>')}
  <g class="gaze">${pair('<circle cx="148" cy="138" r="7.8" fill="#251a22"/><circle cx="148" cy="139" r="6" fill="#886046"/><circle cx="148" cy="138" r="4.7" fill="#211823"/>')}<g fill="white"><circle cx="145" cy="135" r="2.4"/><circle cx="209" cy="135" r="2.4"/></g></g>
  ${pair('<path fill="#2c1921" d="M126 134L132 136Q149 121 164 141Q148 125 133 141Z"/>')}
  </g>
  <path fill="${shadow}" opacity=".55" d="M182 142Q180 155 189 161Q186 167 180 166L170 162L176 162L182 163L185 160Z"/>
  <path fill="#fff" opacity=".36" d="M179 147L176 159L181 160Z"/>
  ${beard?`<path fill="${hair}" opacity=".88" fill-rule="evenodd" d="M118 139Q132 181 155 177Q180 165 205 177Q228 181 242 139Q238 199 190 216Q180 219 170 216Q122 199 118 139M158 179Q180 171 202 179L192 191Q180 188 168 191Z"/>`:''}
  <g transform="translate(0 -4)">
  <path fill="#ad4650" d="M161 183L176 180L180 181L184 180L199 183Q181 199 161 183"/>
  <path id="mouth" style="fill:#542333" d="M165 184Q180 190 195 184"/>
  <path stroke="#ffb49f" stroke-linecap="round" d="M176 189H183"/></g>
  <path fill="url(#locks)" d="${fringe}"/>
  <path fill="none" stroke="${shine}" stroke-width="2" d="M111 108Q118 54 171 48M128 87Q135 60 181 48M211 53Q242 70 241 102"/>
  ${specs?`<g fill="none" stroke="#302935" stroke-width="2.8">${pair('<path d="M123 132Q145 124 170 132Q171 156 149 156Q124 156 123 132Z"/>')}<path d="M170 135Q180 130 190 135"/></g>`:''}
  </g></g>`;
}
export const characters={nova,orbit,miso,sage,portrait,
  resolve(name){return portrait(name)||(['nova','orbit','miso','sage'].includes(name)?this[name]:nova)}
};
