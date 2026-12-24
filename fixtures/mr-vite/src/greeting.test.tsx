// @vitest-environment jsdom
import { render } from '@testing-library/react'
import { expect, test } from 'vitest'
import { Greeting } from './components/Greeting'
test('greeting', () => {
  const { container } = render(<Greeting name="Ada" />)
  expect(container.innerHTML).toMatchSnapshot()
})
