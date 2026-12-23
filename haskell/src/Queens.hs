{-# LANGUAGE CPP #-}
-- | Count the ways to put n queens on a board.
module Queens (boards, validSize, Board) where

import Data.List (nub)
import qualified Data.Set as Set

#include "limits.h"

type Board = [Int]

validSize :: Int -> Bool
validSize n = n > 0 && n < MAX_BOARD

boards :: Int -> [Board]
boards n = go n
  where
    go 0 = [[]]
    go k = [q : b | b <- go (k - 1), q <- [1 .. n], safe q b]

safe :: Int -> Board -> Bool
safe q b = Set.notMember q (Set.fromList b) && and [abs (q - c) /= d | (d, c) <- zip [1 ..] b]
