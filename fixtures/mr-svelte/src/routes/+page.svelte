<script lang="ts">
	import { PUBLIC_SHOP } from '$env/static/public';
	import { price } from '#lib/price';
	let n: number = $state('3');
</script>

<h1>{PUBLIC_SHOP}: {price(n)}</h1>
<img src="/x.png" />
