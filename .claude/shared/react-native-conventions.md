# React Native Conventions

Shared conventions for review agents working with React Native (Expo) code.

## Styling

- **Always** use `StyleSheet.create()` — never inline style objects
- Import theme constants from `@/lib/theme` (colors, spacing, fontSize, borderRadius)
- Use `Platform.OS` checks or `Platform.select()` for platform-specific styles
- Keep styles at bottom of file, co-located with the component

## Lists

- **Always** use `FlatList` for dynamic lists — never `ScrollView` + `.map()`
- `keyExtractor` must use stable unique keys (not array index)
- Wrap `renderItem` callback in `useCallback`
- Use `getItemLayout` when item heights are fixed for performance
- `ScrollView` is fine for static settings/forms (not data-driven lists)

## Safe Areas

- Use `SafeAreaView` from `react-native-safe-area-context` (not React Native's built-in)
- Or use `useSafeAreaInsets()` hook for manual padding
- Never hardcode safe area insets — they vary by device

## Navigation (Expo Router)

- File-based routing in `app/` directory
- Route groups: `(tabs)/`, `(auth)/` — parentheses indicate groups
- Dynamic routes: `[id].tsx` — access via `useLocalSearchParams()`
- Layouts: `_layout.tsx` in each directory
- Use `router.replace()` for auth redirects (prevents back-button issues)
- Use `router.push()` for normal navigation

## State Management

- **Server state**: TanStack Query (useQuery, useMutation)
- **Local UI state**: useState, useReducer
- **Auth state**: React Context via AuthProvider
- No Redux/MobX — keep it simple
- Query key factories for organized cache management

## Testing

- **No MSW** — React Native doesn't support service workers
- Mock at API client level: `jest.mock('@/api/client')`
- Use `@testing-library/react-native` for component tests
- Faker.js factories with `seed(12345)` for reproducible data
- Jest with `expo-jest` preset

## Performance

- `useCallback` for event handlers and list renderers
- `useMemo` for expensive computations
- Avoid creating objects/arrays in render
- Use `React.memo` for pure list items
- `FlatList` props: `removeClippedSubviews`, `maxToRenderPerBatch`, `windowSize`
- Minimize bridge crossings (batch state updates)

## Auth & Security

- Tokens in `expo-secure-store` (device keychain) — NEVER AsyncStorage
- Bearer token auth via `Authorization` header
- Clear tokens on logout
- Protected routes via root `_layout.tsx` redirect

## Common Pitfalls

- Don't use `window` or `document` — they don't exist in React Native
- Don't use CSS classes or `className` — use StyleSheet
- Don't use `<div>`, `<span>` — use `<View>`, `<Text>`
- All text must be inside `<Text>` components
- `onPress` not `onClick`
- `TextInput` not `<input>`
- No CSS media queries — use `Dimensions` or `useWindowDimensions`
