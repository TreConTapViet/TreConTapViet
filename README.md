<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/blackhole-still.webp">
  <img src="assets/blackhole.webp" width="100%" alt="An ASCII-art black hole slowly rotating, with the name nmzint at its centre. The camera zooms in until the name spirals away.">
</picture>

# Trần Nhật Minh

**Frontend-leaning fullstack developer** &nbsp;·&nbsp; Software Engineering student at Saigon University

**Open to fullstack internships** &nbsp;·&nbsp; [minhmamu9559@gmail.com](mailto:minhmamu9559@gmail.com)

[Projects](#projects) &nbsp;·&nbsp; [Contributions](#contributions) &nbsp;·&nbsp; [Skills](#skills) &nbsp;·&nbsp; [Education](#education) &nbsp;·&nbsp; [Contact](#contact) &nbsp;·&nbsp; [Tiếng Việt](README.vi.md)

I build web apps that feel smooth to use and stay easy to change. I write the architecture down first, then code, then polish the details people touch.

<br>

## Projects

### [Smart Wardrobe](https://eniac-beta.vercel.app/welcome)

*SGU Hackathon 2026, team ENIAC (5 people)*

A virtual fitting room. Enter your measurements, dress a 3D mannequin, and let an AI stylist suggest outfits from clothes you own, matched to the weather in your province.

- The mannequin takes your real proportions, and you can turn it to see an outfit from every side
- Upload a photo and AI picks out each piece of clothing for your wardrobe
- Works as a guest, on a phone, in light or dark mode

**Stack:** React, TypeScript, Three.js, Tailwind CSS, Firebase, Express, Gemini API

**[Visit website](https://eniac-beta.vercel.app/welcome)** &nbsp;·&nbsp; [Source code](https://github.com/dtn-cntt-sgu/hackathon2026-ENIAC) &nbsp;·&nbsp; [Architecture](https://github.com/dtn-cntt-sgu/hackathon2026-ENIAC/blob/main/architecture/kien-truc.md)

### [Nhạc Việt](https://github.com/TreConTapViet/HAYLANGNGHEANHDI)

*Solo project*

A vinyl-style music player for 16 young Vietnamese artists. No sign-up and no cookies: pick an artist and the record starts to spin.

- Swipe the record to change songs, control playback from the lock screen, share a link to any track
- Search that works without typing Vietnamese accents
- Designed around a 60 fps budget on mid-range phones: motion uses `transform` and `opacity`, and the video player loads on first tap

**Stack:** React, TypeScript, Zustand, Motion, Media Session API

[Source code](https://github.com/TreConTapViet/HAYLANGNGHEANHDI) &nbsp;·&nbsp; [Design notes](https://github.com/TreConTapViet/HAYLANGNGHEANHDI/tree/main/docs)

<br>

## Contributions

<p><a href="https://trecontapviet.github.io/TreConTapViet/">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/contributions-still.svg">
    <img src="assets/contributions.svg" width="100%" alt="GitHub contributions as green characters orbiting a black hole, with my busiest days">
  </picture>
</a></p>

<p><a href="https://trecontapviet.github.io/TreConTapViet/#claude">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/claude-code-still.svg">
    <img src="assets/claude-code.svg" width="100%" alt="My work with Claude Code as orange characters orbiting a black hole, with my busiest days">
  </picture>
</a></p>

Every character is one contribution, and the closest orbit is my latest active day. Both systems keep updating as I work, and glow when I beat my best day. [Open the interactive version](https://trecontapviet.github.io/TreConTapViet/) to explore each day.

**[Team ENIAC](https://github.com/TreConTapViet/ENIAC/commits/main)**, Smart Wardrobe

- [System architecture documents](https://github.com/TreConTapViet/ENIAC/commit/8c51b3d8937d6b9ef77fb8103599783c3a786dd7): C4 and UML diagrams, a permission model and 6 decision records
- [Guest accounts](https://github.com/TreConTapViet/ENIAC/commit/0da6e98fc891947bf83a0fab7bdd67efc1e25b80) that upgrade to full accounts without losing data, saved locally first and then synced to Firestore
- [Live weather for 34 provinces](https://github.com/TreConTapViet/ENIAC/commit/b99bffe38de470d88d0cb01134481dd4e32ef50e) from a single cached request, with a fallback when the service is down
- [Light and dark themes](https://github.com/TreConTapViet/ENIAC/commit/99e96de0502f4e2ae0596aae8d80390c6b43611c) from one source of truth, and a [mobile layout](https://github.com/TreConTapViet/ENIAC/commit/9d6275d829817ef8321532e4a05063a50656343a)
- [Draggable chat bubble](https://github.com/TreConTapViet/ENIAC/commit/825b9e1d7a8b0f280546b9933a3ff090b0b61a3e) for the AI stylist

I pair-program with Claude Code and credit it openly: [see the co-authored commits](https://github.com/search?q=repo%3ATreConTapViet%2FENIAC+%22Co-Authored-By%3A+Claude%22&type=commits).

<br>

## Skills

- **Frontend:** React, TypeScript, JavaScript, Vite, Tailwind CSS, Motion, Three.js
- **Backend:** Node.js, Express, Firebase Authentication, Firestore, security rules
- **AI:** Gemini API, Claude Code
- **Practice:** Architecture docs, decision records, unit tests for core logic, performance budgets, accessibility
- **Languages:** Vietnamese (native), English (Aptis B1)

<br>

## Education

**Saigon University (SGU)**, Ho Chi Minh City<br>
Software Engineering, cohort K26

<br>

## Contact

I am looking for a fullstack internship. The best way to reach me is email: **[minhmamu9559@gmail.com](mailto:minhmamu9559@gmail.com)**

<br>

<details>
<summary>How the black hole works</summary>

<br>

Every frame is made of text characters. A Python script bends light rays around a Schwarzschild black hole, colours the disk as a glowing black body, then swaps brightness for characters. I directed it and built it together with Claude. The code is in [`assets/blackhole`](assets/blackhole).

References: [Bruneton 2020](https://ebruneton.github.io/black_hole_shader/paper.pdf), [James et al. 2015](https://arxiv.org/abs/1502.03808) (the *Interstellar* paper), [NASA SVS 13326](https://svs.gsfc.nasa.gov/13326).

</details>
