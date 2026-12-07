More evidence from differential testing (YG, lci 5b2d0a9, Windows and WSL):

(runner-made annotations): GitHub makes `error` annotations when it cannot load an action.yml: `Unrecognized named-value: 'env'` in an input default, `Unrecognized function: 'success'` in `post-if: ${{ success() }}`, and `Failed to load .../action.yml`. lci fails the same steps without annotations (`yg-inputs2`, `yg-life`).
