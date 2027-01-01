chrome.action.onClicked.addListener((tab) => {
  if (tab.incognito) return;
  chrome.windows.create({
    type: "popup",
    width: 405,
    height: 510,
    url: chrome.runtime.getURL("panel.html?window=" + tab.windowId),
  });
});
