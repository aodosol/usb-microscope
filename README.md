# 微觀 · USB 顯微鏡

適用於 Raspberry Pi 5 上的 Ubuntu 桌面。支援相機開關、凍結畫面、1–8 倍數位放大、十字準星、比例尺、兩點測距及拍照。

## 驅動程式

Genesys Logic, Inc. Digital Microscope（USB ID `05e3:f12a`）使用 Linux 核心內建的 **`uvcvideo`** 驅動，透過 V4L2 取像。一般不需另裝驅動。程式自動尋找符合此 ID 的裝置，使用 640 × 480 YUY2 影像。

## 安裝與啟動

在程式目錄執行以下指令。安裝桌面捷徑時請使用一般帳號。

```sh
sudo apt install python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-3.0 gir1.2-gstreamer-1.0 gstreamer1.0-plugins-base gstreamer1.0-plugins-good
sh install.sh
```

在桌面搜尋「微觀」，或在程式目錄執行 `/usr/bin/python3 scope.py`。若無法取像，請確認已登入本機桌面、相機未被其他程式占用，再按「開啟相機」。

## 操作

- 左鍵點選刻度尺兩端，輸入已知長度（mm），按「用兩點校正」。再點選物件兩端即可測距。更改光學倍率、工作距離或重新開啟相機後請重新校正。
- 放大後按住右鍵拖曳。拍照會在圖片目錄的「顯微鏡」資料夾儲存原圖及標記圖。
- 關閉相機會停止取像並釋放裝置，USB 仍供電。此機型未提供可用的獨立 LED 控制介面。
