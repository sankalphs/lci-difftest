module Main (main) where

import Queens (boards, validSize)
import System.Environment (getArgs, lookupEnv)
import System.Exit (ExitCode (..), exitWith)
import System.IO (hPutStrLn, stderr)
import Text.Read (readMaybe)

main :: IO ()
main = do
  args <- getArgs
  case args of
    [a] | Just n <- readMaybe a, validSize n -> do
      let c = length (boards n)
      out <- lookupEnv "GITHUB_OUTPUT"
      mapM_ (\p -> appendFile p ("boards=" ++ show c ++ "\n")) out
      putStrLn ("♛ " ++ show c)
      if c == 0 then exitWith (ExitFailure 2) else pure ()
    _ -> hPutStrLn stderr "::error::usage: queens N" >> exitWith (ExitFailure 300)
