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
export const characters={orbit,miso,sage};
