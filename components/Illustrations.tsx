import React from "react";

export function HeroIllustration() {
    return (
        <svg
            viewBox="0 0 520 460"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            className="w-full h-auto max-w-[500px] mx-auto select-none"
            aria-label="Woman using smartphone for care routing near a community clinic"
        >
            {/* Background palm fronds */}
            <g fill="#0E6F68">
                <path d="M90 120 C50 80 20 85 10 105 C45 105 68 115 90 120Z" />
                <path d="M90 120 C65 65 40 40 20 45 C52 65 72 90 90 120Z" />
                <path d="M90 120 C95 60 85 28 65 20 C82 55 86 85 90 120Z" />
                <path d="M90 120 C118 68 135 45 160 40 C130 68 108 92 90 120Z" />
                <rect x="84" y="115" width="12" height="120" rx="4" fill="#174D4A" />

                <path d="M395 95 C355 55 320 55 305 72 C345 75 370 86 395 95Z" />
                <path d="M395 95 C378 45 360 20 340 20 C368 45 382 70 395 95Z" />
                <path d="M395 95 C410 42 425 22 448 25 C425 48 408 72 395 95Z" />
                <path d="M395 95 C438 62 468 62 488 78 C452 80 424 88 395 95Z" />
                <rect x="389" y="92" width="12" height="105" rx="4" fill="#174D4A" />

                <path d="M475 150 C445 120 422 122 412 135 C438 138 456 144 475 150Z" />
                <path d="M475 150 C465 110 458 92 442 90 C460 112 468 130 475 150Z" />
                <path d="M475 150 C495 115 510 105 520 112 C505 128 490 140 475 150Z" />
            </g>

            {/* Mint ground & bushes */}
            <ellipse cx="385" cy="315" rx="135" ry="38" fill="#D5F1E5" />
            <circle cx="310" cy="272" r="24" fill="#0E6F68" />
            <circle cx="335" cy="280" r="18" fill="#15857D" />
            <circle cx="485" cy="282" r="26" fill="#0E6F68" />

            {/* Clinic Building */}
            <g>
                <rect x="355" y="195" width="145" height="98" rx="4" fill="#FFFFFF" />
                <polygon points="340,202 435,142 515,190 515,204 340,204" fill="#E34998" />
                <rect x="405" y="236" width="34" height="57" rx="3" fill="#232B2A" />
                <rect x="454" y="238" width="28" height="24" rx="2" fill="#232B2A" />
                <rect x="368" y="238" width="24" height="24" rx="2" fill="#232B2A" />
                {/* Teal cross */}
                <rect x="424" y="168" width="14" height="42" rx="2" fill="#0B6660" />
                <rect x="410" y="182" width="42" height="14" rx="2" fill="#0B6660" />
            </g>

            {/* Winding road */}
            <path
                d="M368 292 C310 310 330 340 420 355 C488 366 495 405 425 458 L245 458 C320 420 365 385 305 352 C265 330 285 298 355 290 Z"
                fill="#2C3332"
            />
            <path
                d="M352 295 C305 316 325 344 398 362 C448 375 445 415 355 455"
                stroke="#FBF9F2"
                strokeWidth="3"
                strokeDasharray="8 8"
                strokeLinecap="round"
                opacity="0.7"
            />

            {/* Woman in pink sari holding phone */}
            <g>
                {/* Hair bun */}
                <circle cx="132" cy="148" r="24" fill="#1E2424" />
                {/* Head */}
                <circle cx="178" cy="155" r="38" fill="#C9735B" />
                {/* Hair sweeping over head */}
                <path
                    d="M140 155 C140 116 176 108 205 124 C192 140 165 144 152 168 C144 166 140 161 140 155Z"
                    fill="#1E2424"
                />
                {/* Earring & Bindi */}
                <circle cx="152" cy="172" r="4" fill="#F2C94C" />
                <circle cx="204" cy="146" r="2.8" fill="#E34998" />
                {/* Smile & eye */}
                <circle cx="195" cy="154" r="3" fill="#1E2424" />
                <path
                    d="M190 172 Q198 178 205 170"
                    stroke="#1E2424"
                    strokeWidth="2.5"
                    strokeLinecap="round"
                />
                {/* Neck */}
                <rect x="160" y="188" width="24" height="32" rx="8" fill="#C9735B" />

                {/* Teal Blouse */}
                <path
                    d="M118 228 C128 208 195 206 218 228 L235 318 L92 318 Z"
                    fill="#0B6660"
                />

                {/* Right arm reaching for phone */}
                <path
                    d="M210 238 L268 292 L245 312 L195 268 Z"
                    fill="#C9735B"
                />

                {/* Pink Sari drape */}
                <path
                    d="M90 310 L215 218 L242 228 L210 458 L42 458 Z"
                    fill="#E53B96"
                />
                {/* Decorative diagonal sari stripes */}
                <path d="M72 458 L206 254" stroke="#B61F6F" strokeWidth="6" />
                <path d="M114 458 L220 296" stroke="#F884C2" strokeWidth="4" />
                <path d="M158 458 L228 350" stroke="#B61F6F" strokeWidth="5" />

                {/* Left arm holding smartphone */}
                <path
                    d="M108 265 L198 282 L205 260 L125 238 Z"
                    fill="#C9735B"
                />

                {/* Smartphone */}
                <rect
                    x="218"
                    y="185"
                    width="34"
                    height="64"
                    rx="6"
                    transform="rotate(14 218 185)"
                    fill="#1B2423"
                />
                <rect
                    x="222"
                    y="192"
                    width="26"
                    height="46"
                    rx="2"
                    transform="rotate(14 218 185)"
                    fill="#354644"
                />

                {/* Signal Waves */}
                <path
                    d="M262 192 C272 198 274 210 268 220"
                    stroke="#E53B96"
                    strokeWidth="4.5"
                    strokeLinecap="round"
                />
                <path
                    d="M274 182 C290 192 292 214 282 230"
                    stroke="#E53B96"
                    strokeWidth="4.5"
                    strokeLinecap="round"
                />
                <path
                    d="M286 172 C308 186 312 218 296 240"
                    stroke="#E53B96"
                    strokeWidth="4.5"
                    strokeLinecap="round"
                />
            </g>
        </svg>
    );
}

export function BottomCtaIllustration() {
    return (
        <svg
            viewBox="0 0 380 280"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            className="w-full h-auto max-w-[360px] mx-auto select-none"
            aria-label="Smartphone routing a patient directly to a local clinic"
        >
            {/* Pink hand holding phone */}
            <path
                d="M18 275 L18 172 C18 150 42 135 60 135 L118 135 C140 135 152 152 146 174 L132 225 L78 275 Z"
                fill="#E53B96"
            />
            {/* Fingers wrapping */}
            <rect x="128" y="138" width="26" height="16" rx="8" fill="#F064AF" />
            <rect x="125" y="160" width="28" height="16" rx="8" fill="#F064AF" />
            <rect x="120" y="182" width="26" height="16" rx="8" fill="#F064AF" />

            {/* Phone chassis */}
            <g transform="rotate(8 96 145)">
                <rect x="58" y="62" width="76" height="136" rx="12" fill="#1F2423" />
                <rect x="66" y="76" width="60" height="106" rx="4" fill="#FAF8F1" />
                {/* Map pin */}
                <path
                    d="M96 86 C85 86 78 94 78 104 C78 117 96 134 96 134 C96 134 114 117 114 104 C114 94 107 86 96 86Z"
                    fill="#E53B96"
                />
                <circle cx="96" cy="103" r="6" fill="#FAF8F1" />
                {/* ECG pulse line */}
                <path
                    d="M72 156 H84 L89 144 L96 168 L103 148 L108 156 H120"
                    stroke="#0B6660"
                    strokeWidth="3.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                />
            </g>

            {/* Motion sparks */}
            <line x1="48" y1="56" x2="62" y2="66" stroke="#E53B96" strokeWidth="4" strokeLinecap="round" />
            <line x1="36" y1="74" x2="52" y2="79" stroke="#E53B96" strokeWidth="4" strokeLinecap="round" />
            <line x1="66" y1="42" x2="72" y2="56" stroke="#E53B96" strokeWidth="4" strokeLinecap="round" />

            {/* Dotted connecting route */}
            <path
                d="M158 165 C195 182 238 175 268 134"
                stroke="#222A29"
                strokeWidth="4.5"
                strokeDasharray="2 11"
                strokeLinecap="round"
            />

            {/* Hospital icon on right */}
            <g>
                <circle cx="230" cy="116" r="14" fill="#0E6F68" />
                <circle cx="332" cy="116" r="14" fill="#0E6F68" />
                <rect x="234" y="92" width="96" height="44" rx="4" fill="#FFFFFF" stroke="#222A29" strokeWidth="2.5" />
                <rect x="256" y="72" width="52" height="64" rx="3" fill="#FFFFFF" stroke="#222A29" strokeWidth="2.5" />
                {/* Cross */}
                <rect x="278" y="80" width="8" height="22" rx="1" fill="#E53B96" />
                <rect x="271" y="87" width="22" height="8" rx="1" fill="#E53B96" />
                {/* Door & windows */}
                <rect x="275" y="114" width="14" height="22" fill="#222A29" />
                <rect x="242" y="102" width="8" height="8" fill="#0B6660" />
                <rect x="242" y="116" width="8" height="8" fill="#0B6660" />
                <rect x="314" y="102" width="8" height="8" fill="#0B6660" />
                <rect x="314" y="116" width="8" height="8" fill="#0B6660" />
                <line x1="215" y1="136" x2="352" y2="136" stroke="#222A29" strokeWidth="2.5" strokeLinecap="round" />
            </g>
        </svg>
    );
}