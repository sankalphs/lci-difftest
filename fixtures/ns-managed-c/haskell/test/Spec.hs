module Main (main) where

import Control.Exception (SomeException, evaluate, try)
import Queens (boards, validSize)
import System.Environment (getArgs)
import System.Exit (exitFailure)

cases :: [(String, Bool)]
cases =
  [ ("one", length (boards 1) == 1)
  , ("three", null (boards 3))
  , ("six", length (boards 6) == 4)
  , ("first of eight", head (boards 8) == [4, 2, 7, 3, 6, 8, 5, 1])
  , ("limit", validSize 12 && not (validSize 13) && not (validSize 0))
  ]

main :: IO ()
main = do
  args <- getArgs
  rs <- mapM run cases
  case args of
    ["--junit", f] -> writeFile f (unlines (["<testsuite>"] ++ ["<testcase name=\"" ++ n ++ "\"/>" | (n, _) <- rs] ++ ["</testsuite>"]))
    _ -> pure ()
  if all snd rs then pure () else exitFailure
  where
    run (n, b) = do
      r <- try (evaluate b) :: IO (Either SomeException Bool)
      let ok = either (const False) id r
      putStrLn (if ok then "ok " ++ n else "::error file=haskell/test/Spec.hs,title=spec::" ++ n)
      pure (n, ok)
