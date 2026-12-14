/* Small progressive enhancements. No tracking, no external requests. */
(function () {
  "use strict";

  // Set the real release URL once the repository is published.
  var RELEASE_URL = "https://github.com/MCharan03/intel-engineered-bengaluru/releases/latest";
  var links = document.querySelectorAll("[data-release-link]");
  for (var i = 0; i < links.length; i++) {
    if (RELEASE_URL.indexOf("/OWNER/REPO/") === -1) {
      links[i].href = RELEASE_URL;
    } else {
      links[i].href = "#download";
      links[i].title = "The public release link is added when the repository is published.";
    }
  }

  // Only one video plays at a time.
  var videos = document.querySelectorAll("video");
  for (var v = 0; v < videos.length; v++) {
    videos[v].addEventListener("play", function () {
      for (var other = 0; other < videos.length; other++) {
        if (videos[other] !== this) {
          videos[other].pause();
        }
      }
    });
  }

  // Click the checksum to copy it.
  var sha = document.querySelector(".sha code");
  if (sha && navigator.clipboard) {
    sha.style.cursor = "pointer";
    sha.title = "Click to copy";
    sha.addEventListener("click", function () {
      navigator.clipboard.writeText(sha.textContent.trim());
      var old = sha.textContent;
      sha.textContent = "copied";
      setTimeout(function () { sha.textContent = old; }, 1200);
    });
  }
})();
