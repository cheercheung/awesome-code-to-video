import {Config} from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg');
Config.setOverwriteOutput(true);
// If Remotion cannot download its headless browser, point it at a local Chrome:
// Config.setBrowserExecutable('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome');
