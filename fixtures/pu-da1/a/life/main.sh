#!/bin/sh
echo "DIFF::$INPUT_K.main=$1 $RE"
echo "o=out-$INPUT_K" >> $GITHUB_OUTPUT
echo "::set-output name=sum::old"
echo "FROMDOCKER=/github/workspace/x" >> $GITHUB_ENV
echo "/github/workspace/bin" >> $GITHUB_PATH
echo "st=/github/workspace/$INPUT_K" >> $GITHUB_STATE
echo "### sum $INPUT_K" >> $GITHUB_STEP_SUMMARY
echo "::add-mask::hunter2"
echo "DIFF::$INPUT_K.masked=x hunter2 y"
echo "::warning file=/github/workspace/a.txt,line=3::warn from docker"
echo "::add-path::/x"
mkdir -p /github/workspace/bin; printf '#!/bin/sh\necho tool-ran\n' > /github/workspace/bin/mytool; chmod 755 /github/workspace/bin/mytool
echo data > /github/home/hf
exit $INPUT_MAIN
