# Publishing instructions

Everything here needs the owner's approval. Nothing has been pushed, published or
uploaded.

## Status, 14 December 2026

Done with owner approval:

- Licence MIT, confirmed by the owner.
- Repository `https://github.com/MCharan03/intel-engineered-bengaluru`
  created, public, and pushed. Branch `main`, commit `212c0e8`.
- The Download button already points at
  `https://github.com/MCharan03/intel-engineered-bengaluru/releases/latest`.

Not done: the release upload and the site publication. The owner kept both.

## 0. What is ready

| Item | Path | State |
| --- | --- | --- |
| Repository tree | project root with `.gitignore` | Staged, no repository yet |
| README | `README.md` | Written |
| Licence | `LICENSE` (MIT proposal) | Needs owner approval |
| Third-party notices | `NOTICE.md` | Written |
| Website | `website/` | Built, tested locally |
| Release archive | `release/FINAL/INTEL-Engineered-BENGALURU-Windows.zip` | Unchanged, hash verified |
| Videos | `evidence/bengaluru/final/*.mp4`, copied to `website/assets/video/` | Final |
| Screenshots | `website/assets/shots/` and `evidence/bengaluru/final/submission_screenshots/` | Final |

The repository excludes `runtime/`, `release/`, `submission/`, `evidence/`,
`archive/` and large source archives. They are distributed as release assets.

## 1. The repository (done)

The repository exists and is public, with one commit on `main`.

Clone it with:

```bash
git clone https://github.com/MCharan03/intel-engineered-bengaluru.git
```

The first commit was checked:

- `git status --short` lists no file under `runtime/`, `release/`,
  `submission/` or `evidence/`.
- No file is larger than 100 MB. The largest tracked file should be
  `website/assets/video/gameplay.mp4` at 32 MB.
- `LICENSE` matches the owner's decision.

## 2. Later changes

```bash
cd "/d/intel engineeried bengaluru"
git add -A && git commit -m "Describe the change" && git push
```

## 3. Upload the Windows release

1. Open **Releases → Draft a new release**.
2. Tag `v1.0.0`, title `INTEL Engineered BENGALURU 1.0.0`.
3. Upload `release/FINAL/INTEL-Engineered-BENGALURU-Windows.zip` and
   `release/FINAL/INTEL-Engineered-BENGALURU-Windows.zip.sha256`.
4. Paste this body:

```
Windows 10/11 x64, Intel integrated graphics, offline, no installer.
Extract the archive and run "INTEL Engineered BENGALURU.exe" or "Launch.cmd".

Size: 274 MiB
SHA-256: 79ea0c72242cd2d5ac8c83a25152611c0004c61fd88afa9f177783b63c4f26a8

The surrogate was trained on synthetic scenarios and is not validated against
observed Bengaluru flooding. The district is fictional.
```

5. Publish the release.

## 4. The website is already pointed at the release

`website/index.html` and `website/app.js` use
`https://github.com/MCharan03/intel-engineered-bengaluru/releases/latest`, so the
Download button follows the newest release. No edit is needed. Until the first
release exists that URL returns 404.

## 5. Publish the website

The site is static. Any of these work:

- **GitHub Pages (recommended).** Settings → Pages → Source: *Deploy from a
  branch* → `main` → folder `/docs` or `/root`. Because the site lives in
  `website/`, either add a Pages workflow or copy `website/` to the branch root.
  A workflow using `actions/upload-pages-artifact` with `path: website` is the
  cleanest option.
- **Any static host.** Upload the contents of `website/` as-is. No build step
  and no server code.

After publishing, open the URL and check: video plays, gallery images load, the
download button points at the release, and the page works without JavaScript.

## 6. Keep the evidence with the code

`evidence/` is excluded from the repository because it holds 2.3 GB of captures.
Keep it in the submission folder and on the owner's disk. If the judges ask for
raw measurements, upload the four small JSON reports:

```
evidence/bengaluru/final/science-validation.json
evidence/bengaluru/final/judge-demo-report.json
evidence/bengaluru/final/audio-report.json
evidence/bengaluru/final/performance/
```

## 7. Final checklist

- [ ] Owner approves the licence and the repository name.
- [ ] Owner approves the push.
- [ ] Release published and the archive hash matches the sidecar.
- [ ] Website URL replaced in `index.html` and `app.js`.
- [ ] Website published and opened once on a phone and once on a desktop.
- [ ] Submission form filled with the site URL, the release URL and the two
      video URLs.
- [ ] Owner confirms the answer about the live game link.

## Rollback

Nothing here deletes local files. To undo a published mistake, edit the release,
change the Pages source, or make a revert commit. The archive and its hash do not
change.
