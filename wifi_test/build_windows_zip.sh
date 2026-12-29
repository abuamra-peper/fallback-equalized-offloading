set -e; cd ~/wifi; B=bundle/wifi_test; mkdir -p $B
if [ ! -d nupkg ]; then mkdir nupkg; unzip -q pkg/python.nupkg -d nupkg; mkdir -p py; cp -r nupkg/tools py/python; for w in pkg/whl/*.whl; do unzip -q -o $w -d py/python/Lib/site-packages; done
 cd py/python; ls; ls Lib/site-packages; find . -path '*data/*' -name '*140*.dll' | head
 rm -rf Lib/test Lib/ensurepip Lib/idlelib Lib/tkinter Lib/turtledemo include libs Lib/site-packages/pip* tcl; find Lib/site-packages/numpy Lib/site-packages/onnxruntime -type d -name tests -prune -exec rm -rf {} +; rm -rf Lib/site-packages/onnxruntime/{transformers,quantization,tools,datasets}
 find . -name __pycache__ -prune -exec rm -rf {} +; for f in $(find . -path '*.data/data/*' -name '*.dll'); do cp -n $f .; done; cd ~/wifi; fi
rsync -a --delete --exclude python --exclude __pycache__ /mnt/project-files/wifi_test/app/ $B/app/ 2>/dev/null || { rm -rf $B/app; cp -r /mnt/project-files/wifi_test/app $B/app; }
cp /mnt/project-files/wifi_test/run_test.bat $B/; [ -d $B/app/python ] || cp -r py/python $B/app/python; du -sh $B
